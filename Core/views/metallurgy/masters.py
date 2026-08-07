"""Views for metallurgy ticket management."""

import json
import traceback
from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from Accounts.models import Employee
from Core.tasks import send_metallurgy_ticket_created_mail
from Core.trigger import get_menu_mail_recipients, notify_metallurgy_report_pending
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.metallurgy import (
    InhouseMaster,
    MetallurgyInstrument,
    MetallurgyReport,
    MetallurgyTicket,
    MetallurgyUserMaster,
    ProcessMaster,
    ScaleMaster,
    Specpartmaster,
    VendorMaster,
)
from ...views.metallurgy.met_extras import (
    approval_users_qs_for_ticket,
    build_filter,
    get_scope,
)

DIVISION_WISE_PLANT_CODE = "123"


@login_required(login_url="signin")
def create_ticket(request):
    """Create a new metallurgy ticket if user is authorized."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)
        surface_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="SURFACE",
            is_active=True,
        ).order_by("scale_name")

        core_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="CORE",
            is_active=True,
        ).order_by("scale_name")

        ecd_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="ECD",
            is_active=True,
        ).order_by("scale_name")
        if request.method == "POST":
            try:
                date = request.POST["date"]
                # Disable future dates
                if date > timezone.now().date().isoformat():
                    messages.error(request, "Future dates are not allowed.")
                    return render(
                        request,
                        "metallurgy/create_ticket.html",
                        {
                            "parts": Specpartmaster.objects.filter(**plant_filter),
                            "processes": ProcessMaster.objects.filter(**plant_filter),
                            "vendors": VendorMaster.objects.filter(**plant_filter),
                            "inhouse": InhouseMaster.objects.filter(**plant_filter),
                            "surface_scales": surface_scales,
                            "core_scales": core_scales,
                            "ecd_scales": ecd_scales,
                            "now": timezone.now(),
                        },
                    )
                shift = request.POST["shift"]
                received_from = (
                    request.POST.get("received_from", "").strip()
                    or request.POST.get("vendor", "").strip()
                    or "GEAR INWARD"
                )
                part_number = request.POST["part_number"]
                part_name = request.POST["part_name"]
                sampling_qty = request.POST["sampling_qty"]
                process = request.POST.get("process")
                vendor_type = request.POST.get("vendor_type")
                vendor = request.POST.get("vendor", "").strip()
                if not vendor:
                    messages.error(request, "Please select Inhouse Loc or Vendor.")
                    return render(
                        request,
                        "metallurgy/create_ticket.html",
                        {
                            "parts": Specpartmaster.objects.filter(**plant_filter),
                            "processes": ProcessMaster.objects.filter(**plant_filter),
                            "vendors": VendorMaster.objects.filter(**plant_filter),
                            "inhouse": InhouseMaster.objects.filter(**plant_filter),
                            "surface_scales": surface_scales,
                            "core_scales": core_scales,
                            "ecd_scales": ecd_scales,
                            "now": timezone.now(),
                        },
                    )
                batch_number = request.POST.get("batch_number")
                batch_qty = request.POST.get("batch_qty")
                batch_scale = request.POST.get("batch_qty_scale")
                material_grade = request.POST.get("material_grade")
                customer_email = request.POST.get("customer_email")
                mail_id = request.POST.get("mail_id")
                spec_surface_min = request.POST.get("spec_surface_min")
                spec_surface_max = request.POST.get("spec_surface_max")
                spec_surface_scale = request.POST.get("spec_surface_scale")
                spec_core_min = request.POST.get("spec_core_min")
                spec_core_max = request.POST.get("spec_core_max")
                spec_core_scale = request.POST.get("spec_core_scale")
                spec_casedepth_min = request.POST.get("spec_casedepth_min")
                spec_casedepth_max = request.POST.get("spec_casedepth_max")
                spec_ecd_scale = request.POST.get("spec_ecd_scale")
                microcase_spec = request.POST.get("microcase_spec")
                microcore_spec = request.POST.get("microcore_spec")
                spec_gbo = request.POST.get("spec_gbo")
                spec_carbide = request.POST.get("spec_carbide")
                part_drawing = request.FILES.get("part_drawing")
                report_register_no = generate_report_no()
                reference_no = generate_reference_no()
                customer_name = request.POST.get("customer_name")
                customer_part_no = request.POST.get("customer_part_no")
                insepction_stage = request.POST.get("inspec_stage")
                selected_part = Specpartmaster.objects.filter(
                    part_no=part_number,
                    **plant_filter,
                ).first()

                if selected_part:
                    if not spec_surface_min:
                        spec_surface_min = selected_part.surface_min
                    if not spec_surface_max:
                        spec_surface_max = selected_part.surface_max
                    if not spec_core_min:
                        spec_core_min = selected_part.core_min
                    if not spec_core_max:
                        spec_core_max = selected_part.core_max
                    if not spec_casedepth_min:
                        spec_casedepth_min = selected_part.ecd_min
                    if not spec_casedepth_max:
                        spec_casedepth_max = selected_part.ecd_max
                    if not microcase_spec:
                        microcase_spec = selected_part.case_micro
                    if not microcore_spec:
                        microcore_spec = selected_part.core_micro
                    if not spec_gbo:
                        spec_gbo = selected_part.gbo
                    if not spec_carbide:
                        spec_carbide = selected_part.carbide
                    if not customer_name:
                        customer_name = selected_part.customer_name
                    if not customer_part_no:
                        customer_part_no = selected_part.customer_part_no
                    if not material_grade:
                        material_grade = selected_part.mat_grade
                    if selected_part.image:
                        part_drawing = selected_part.image

                data = {
                    "date": date,
                    "shift": shift,
                    "received_from": received_from,
                    "part_number": part_number,
                    "part_name": part_name,
                    "sampling_qty": sampling_qty,
                    "process": process,
                    "vendor_type": vendor_type,
                    "vendor_details": vendor,
                    "batch_number": batch_number,
                    "batch_qty": batch_qty,
                    "batch_qty_scale": batch_scale,
                    "material_grade": material_grade,
                    "customer_email": customer_email,
                    "mail_id": mail_id,
                    "report_register_no": report_register_no,
                    "reference_no": reference_no,
                    "spec_surface_scale": spec_surface_scale,
                    "spec_core_scale": spec_core_scale,
                    "spec_casedepth_scale": spec_ecd_scale,
                    "status": "created",
                }

                for k, v in data.items():
                    print(f"{k}: {v} ({len(str(v)) if v else 0})")
                ticket = MetallurgyTicket.objects.create(
                    plant=plant_obj,
                    division=division_obj,
                    date=date,
                    shift=shift,
                    received_from=received_from,
                    part_number=part_number,
                    part_name=part_name,
                    sampling_qty=sampling_qty,
                    process=process,
                    vendor_type=vendor_type,
                    vendor_details=vendor,
                    batch_number=batch_number,
                    batch_qty=batch_qty,
                    batch_qty_scale=batch_scale,
                    material_grade=material_grade,
                    customer_email=customer_email,
                    mail_id=mail_id,
                    report_register_no=report_register_no,
                    reference_no=reference_no,
                    spec_surface_min=spec_surface_min,
                    spec_surface_max=spec_surface_max,
                    spec_surface_scale=spec_surface_scale,
                    spec_core_min=spec_core_min,
                    spec_core_max=spec_core_max,
                    spec_core_scale=spec_core_scale,
                    spec_casedepth_min=spec_casedepth_min,
                    spec_casedepth_max=spec_casedepth_max,
                    spec_casedepth_scale=spec_ecd_scale,
                    cut_off=request.POST.get("cut_off"),
                    case_micro_spec=microcase_spec,
                    ticket_created_by=request.user.get_full_name()
                    or request.user.username,
                    core_micro_spec=microcore_spec,
                    spec_gbo=spec_gbo,
                    spec_carbide=spec_carbide,
                    part_drawing=part_drawing,
                    customer_name=customer_name,
                    customer_part_no=customer_part_no,
                    inspection_stage=insepction_stage,
                    status="created",
                )
                spec_part = Specpartmaster.objects.filter(
                    part_no=part_number,
                    **plant_filter,
                ).first()
                AssetLogs.log(
                    request, "0", f"created ticket {ticket.report_register_no}"
                )
                try:
                    recipients = get_menu_mail_recipients(
                        plant=plant_obj,
                        menu_code="METALLURGY",
                        division=division_obj,
                    )
                    send_metallurgy_ticket_created_mail(
                        recipients["to"],
                        recipients["cc"],
                        recipients["bcc"],
                        {
                            "ticket": ticket,
                            "plant": plant_obj,
                            "division": division_obj,
                            "created_by": request.user.get_full_name()
                            or request.user.username,
                        },
                    )
                except Exception as mail_exc:
                    CreateLog(
                        request,
                        "2",
                        f"Mail send failed for ticket {ticket.report_register_no}: {str(mail_exc)}",
                    )
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {
                        "ticket": ticket,
                        "ticket_success": {
                            "reference_no": ticket.reference_no,
                            "report_register_no": ticket.report_register_no,
                        },
                        "parts": Specpartmaster.objects.filter(**plant_filter),
                        "processes": ProcessMaster.objects.filter(**plant_filter),
                        "vendors": VendorMaster.objects.filter(**plant_filter),
                        "inhouse": InhouseMaster.objects.filter(**plant_filter),
                        "spec_part": spec_part,
                        "surface_scales": surface_scales,
                        "core_scales": core_scales,
                        "ecd_scales": ecd_scales,
                        "now": timezone.now(),
                    },
                )

            except Exception:

                CreateLog(
                    request, "2", f"Failed to create ticket: {traceback.format_exc()}"
                )
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {
                        "error": "Something Went Wrong..",
                        "parts": Specpartmaster.objects.filter(**plant_filter),
                        "processes": ProcessMaster.objects.filter(**plant_filter),
                        "vendors": VendorMaster.objects.filter(**plant_filter),
                        "inhouse": InhouseMaster.objects.filter(**plant_filter),
                        "surface_scales": surface_scales,
                        "core_scales": core_scales,
                        "ecd_scales": ecd_scales,
                        "now": timezone.now(),
                    },
                )

        return render(
            request,
            "metallurgy/create_ticket.html",
            {
                "parts": Specpartmaster.objects.filter(**plant_filter),
                "processes": ProcessMaster.objects.filter(**plant_filter),
                "vendors": VendorMaster.objects.filter(**plant_filter),
                "inhouse": InhouseMaster.objects.filter(**plant_filter),
                "surface_scales": surface_scales,
                "core_scales": core_scales,
                "ecd_scales": ecd_scales,
                "now": timezone.now(),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def generate_report_no():
    """Generate the next report register number in the format IRYYYY-XXX."""
    current_year = datetime.now().year
    prefix = f"IR{current_year}"

    # Filter tickets for the current year
    last_ticket = (
        MetallurgyTicket.objects.filter(report_register_no__startswith=prefix)
        .order_by("id")
        .last()
    )

    if not last_ticket:
        next_seq = 1
    else:
        last_no = last_ticket.report_register_no.split("-")[-1]
        next_seq = int(last_no) + 1

    return f"{prefix}-{str(next_seq).zfill(3)}"


def generate_reference_no():
    """Generate the next unique reference number for metallurgy ticket."""
    last_ticket = MetallurgyTicket.objects.order_by("-id").first()
    if not last_ticket or not last_ticket.reference_no:
        return "LGBmtgref001"
    try:
        last_number = int(last_ticket.reference_no.replace("LGBmtgref", ""))
    except ValueError:
        last_number = 0
    new_number = last_number + 1
    return f"LGBmtgref{new_number:03d}"


def edit_ticket(request, reference_no):
    """Allow editing of a metallurgy ticket."""
    ticket = get_object_or_404(MetallurgyTicket, reference_no=reference_no)
    if request.method == "POST":
        try:
            ticket.part_number = request.POST["part_number"]
            ticket.part_name = request.POST["part_name"]
            ticket.sampling_qty = request.POST["sampling_qty"]
            ticket.reference_no = request.POST["iom_ref_no"]
            ticket.process = request.POST["process"]
            ticket.vendor_details = request.POST["vendor"]
            ticket.batch_number = request.POST["batch_number"]
            ticket.batch_qty = request.POST["batch_qty"]
            ticket.received_from = request.POST["received_from"]
            ticket.shift = request.POST["shift"]
            ticket.date = request.POST["date"]
            ticket.save()
            CreateLog(request, "1", f"Edited metallurgy ticket {reference_no}")
            return redirect("qr_reference_list")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to edit metallurgy ticket {reference_no}: {str(e)}",
            )
            raise
    return render(request, "metallurgy/edit_ticket.html", {"ticket": ticket})


def view_ticket(request, report_register_no):
    """View the ticket and its related reports."""
    ticket = get_object_or_404(MetallurgyTicket, report_register_no=report_register_no)
    results = MetallurgyReport.objects.filter(ticket=ticket)
    return render(
        request, "metallurgy/view_ticket.html", {"ticket": ticket, "results": results}
    )


@login_required(login_url="signin")
def fill_metallurgy_form(request, report_register_no):
    """Handle filling out the metallurgy form for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:

        ticket = get_object_or_404(
            MetallurgyTicket, report_register_no=report_register_no.strip()
        )

        if request.method == "POST":
            try:
                _, plant_code, division_obj = get_scope(request, employee, user_role)
                if (
                    plant_code == DIVISION_WISE_PLANT_CODE
                    and division_obj
                    and ticket.division_id is None
                ):
                    ticket.division = division_obj
                    ticket.save(update_fields=["division"])

                observation_json = request.POST.get("observation_table", "").strip()
                parsed_observation = {}
                if observation_json:
                    try:
                        parsed_observation = json.loads(observation_json)
                    except json.JSONDecodeError:
                        parsed_observation = {}

                case_depths = [
                    "0.05",
                    "0.10",
                    "0.20",
                    "0.30",
                    "0.40",
                    "0.50",
                    "0.60",
                    "0.70",
                ]
                observation_table = {
                    "depth_values": [],
                    "case_micro": request.POST.get("obs_case_micro", ""),
                    "core_micro": request.POST.get("obs_core_micro", ""),
                    "gbo": request.POST.get("obs_gbo", ""),
                    "carbide": request.POST.get("obs_carbide", ""),
                }
                if parsed_observation:
                    observation_table.update(parsed_observation)
                    summary_data = parsed_observation.get("summary", {})
                    observation_table["case_micro"] = summary_data.get(
                        "case_micro",
                        observation_table.get("case_micro", ""),
                    )
                    observation_table["core_micro"] = summary_data.get(
                        "core_micro",
                        observation_table.get("core_micro", ""),
                    )
                    observation_table["gbo"] = summary_data.get(
                        "gbo",
                        observation_table.get("gbo", ""),
                    )
                    observation_table["carbide"] = summary_data.get(
                        "carbide",
                        observation_table.get("carbide", ""),
                    )

                specification = {
                    "spec_surface_scale": request.POST.get("spec_surface_scale", ""),
                    "spec_core_scale": request.POST.get("spec_core_scale", ""),
                    "spec_casedepth_scale": request.POST.get(
                        "spec_casedepth_scale", ""
                    ),
                    "case_micro_spec": request.POST.get("case_micro_spec", ""),
                    "core_micro_spec": request.POST.get("core_micro_spec", ""),
                    "spec_gbo": request.POST.get("spec_gbo", ""),
                    "spec_carbide": request.POST.get("spec_carbide", ""),
                }

                def safe_split(value):
                    try:
                        parts = [p.strip() for p in str(value).split("-")]
                        return (parts[0], parts[1]) if len(parts) == 2 else ("", "")
                    except Exception:
                        return "", ""

                ticket.spec_surface_min, ticket.spec_surface_max = safe_split(
                    specification["spec_surface_scale"]
                )
                ticket.spec_core_min, ticket.spec_core_max = safe_split(
                    specification["spec_core_scale"]
                )
                ticket.spec_casedepth_min, ticket.spec_casedepth_max = safe_split(
                    specification["spec_casedepth_scale"]
                )

                ticket.case_micro_spec = specification["case_micro_spec"]
                ticket.core_micro_spec = specification["core_micro_spec"]
                ticket.spec_gbo = specification["spec_gbo"]
                ticket.spec_carbide = specification["spec_carbide"]
                ticket.save()

                if not observation_table.get("depth_values"):
                    for idx, depth in enumerate(case_depths, start=1):
                        observation_table["depth_values"].append(
                            {
                                "depth": depth,
                                "pcd": request.POST.get(
                                    f"pcd_{depth.replace('.', '')}", ""
                                ),
                                "surface": request.POST.get(f"s{idx}", ""),
                                "core": request.POST.get(f"r{idx}", ""),
                            }
                        )
                    for key, value in request.POST.items():
                        if key.startswith("pcd_") and key not in [
                            f"pcd_{depth.replace('.', '')}" for depth in case_depths
                        ]:
                            depth = key.replace("pcd_", "").replace("_", ".")
                            sample_index = key.replace("pcd_", "")

                            observation_table["depth_values"].append(
                                {
                                    "depth": depth,
                                    "pcd": value,
                                    "surface": request.POST.get(f"s{sample_index}", ""),
                                    "core": request.POST.get(f"r{sample_index}", ""),
                                }
                            )

                observation_table["depth_values"] = sorted(
                    observation_table.get("depth_values", []),
                    key=lambda x: float(x.get("depth", 0)),
                )
                defaults = {
                    "plant": ticket.plant,
                    "division": ticket.division,
                    "surface_hardness": request.POST.get("obs_surface", ""),
                    "core_hardness": request.POST.get("obs_core", ""),
                    "effective_case_depth": request.POST.get("obs_depth", ""),
                    "observation_table": observation_table,
                    "case_micro": request.POST.get("case_micro", ""),
                    "core_micro": request.POST.get("core_micro", ""),
                    "gbo": observation_table.get("gbo", ""),
                    "cut_off_value": request.POST.get("cut_off_value", 500),
                    "remarks": request.POST.get("remarks", ""),
                    "disposition": request.POST.get("disposition", ""),
                    "checked_by": request.user.get_full_name() or request.user.username,
                    "verified_by": request.POST.get("verified_by", ""),
                    "approved_by": request.POST.get("approved_by", ""),
                    "instruments_used": request.POST.getlist("instruments_used"),
                    "micro_case_magnification": request.POST.get(
                        "micro_case_magnification", ""
                    ),
                    "micro_core_magnification": request.POST.get(
                        "micro_core_magnification", ""
                    ),
                    "micro_gbo_magnification": request.POST.get(
                        "micro_gbo_magnification", ""
                    ),
                    "micro_carbide_magnification": request.POST.get(
                        "micro_carbide_magnification", ""
                    ),
                    "submitted_by": (
                        request.user.username
                        if request.user.is_authenticated
                        else "Operator"
                    ),
                }

                if "micro_photo_case" in request.FILES:
                    defaults["micro_photo_case"] = request.FILES["micro_photo_case"]
                if "micro_photo_core" in request.FILES:
                    defaults["micro_photo_core"] = request.FILES["micro_photo_core"]
                if "micro_photo_scale" in request.FILES:
                    defaults["micro_other"] = request.FILES["micro_photo_scale"]
                if "micro_photo_nmtp" in request.FILES:
                    defaults["micro_nmtp"] = request.FILES["micro_photo_nmtp"]

                report, _ = MetallurgyReport.objects.update_or_create(
                    ticket=ticket,
                    defaults=defaults,
                )

                # Update ticket status
                ticket.inspected_by = (
                    request.user.get_full_name() or request.user.username
                )
                ticket.status = "solved"
                ticket.save(update_fields=["inspected_by", "status"])

                try:
                    notify_metallurgy_report_pending(
                        ticket, report, report.submitted_by, request=request
                    )
                except Exception as mail_exc:
                    print(
                        "Metallurgy pending notification (fill_metallurgy_form):",
                        mail_exc,
                    )

                messages.success(
                    request,
                    f"Report {ticket.report_register_no} submitted successfully.",
                )
                return redirect("solve_metallurgy_ticket")
            except Exception:
                AssetLogs.log(
                    request,
                    "2",
                    f"Error saving metallurgy form {traceback.format_exc()}",
                )
                CreateLog(
                    request,
                    "2",
                    f"Error saving metallurgy form {traceback.format_exc()}",
                )
                return HttpResponseBadRequest("Error saving data")
        # Get current scope
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)

        instrument_filter = {
            "plant": plant_obj,
        }

        if plant_code == DIVISION_WISE_PLANT_CODE:
            instrument_filter["division"] = division_obj

        instrument_choices = MetallurgyInstrument.objects.filter(
            **instrument_filter
        ).order_by("instrument_id")
        return render(
            request,
            "metallurgy_operator/metallurgy_operator.html",
            {
                "ticket": ticket,
                "show_gbo_carbide": bool(
                    (ticket.spec_gbo and str(ticket.spec_gbo).strip())
                    or (ticket.spec_carbide and str(ticket.spec_carbide).strip())
                ),
                "today": timezone.now(),
                "approval_users": approval_users_qs_for_ticket(ticket),
                "instrument_choices": instrument_choices,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def part_master_page(request):
    """View and manage the part master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        master_filter = build_filter(plant_obj, plant_code, division_obj)
        surface_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="SURFACE",
            is_active=True,
        ).order_by("scale_name")

        core_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="CORE",
            is_active=True,
        ).order_by("scale_name")

        ecd_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="ECD",
            is_active=True,
        ).order_by("scale_name")
        if request.method == "POST":
            part_id = request.POST.get("part_id")
            part_no = request.POST.get("part_no", "").strip()
            part_name = request.POST.get("part_name", "").strip()
            customer_name = request.POST.get("customer_name", "").strip()
            customer_part_no = request.POST.get("customer_part_no", "").strip()
            material_grade = request.POST.get("mat_grade", "").strip()
            image = request.FILES.get("image")
            # 🔹 Basic validation
            if not part_no or not part_name:
                messages.error(request, "Part No and Part Name are required!")
                return redirect("part_master_page")

            # 🔹 Duplicate check (UPDATED ✅)
            existing_qs = Specpartmaster.objects.filter(
                **master_filter,
                part_no__iexact=part_no,
                customer_part_no__iexact=customer_part_no,
            )

            if part_id:
                existing_qs = existing_qs.exclude(id=part_id)

            if existing_qs.exists():
                messages.error(
                    request,
                    f"Part '{part_no}' with Customer Part '{customer_part_no}' already exists!",
                )
                return redirect("part_master_page")

            # 🔹 Create / Update
            if part_id:
                part = get_object_or_404(Specpartmaster, id=part_id, **master_filter)
                action = "updated"
            else:
                part = Specpartmaster(plant=plant_obj, division=division_obj)
                action = "created"

            # 🔹 Assign fields
            part.part_no = part_no
            part.part_name = part_name
            part.customer_name = customer_name or None
            part.customer_part_no = customer_part_no or None
            part.division = division_obj
            part.surface_min = request.POST.get("surface_min") or None
            part.surface_max = request.POST.get("surface_max") or None
            part.core_min = request.POST.get("core_min") or None
            part.core_max = request.POST.get("core_max") or None
            part.ecd_min = request.POST.get("ecd_min") or None
            part.ecd_max = request.POST.get("ecd_max") or None
            part.surface_scale = request.POST.get("surface_scale")
            part.core_scale = request.POST.get("core_scale")
            part.ecd_scale = request.POST.get("ecd_scale")
            part.cut_off = request.POST.get("cut_off")
            part.case_micro = request.POST.get("case_micro")
            part.core_micro = request.POST.get("core_micro")
            part.gbo = request.POST.get("gbo")
            part.carbide = request.POST.get("carbide")
            part.mat_grade = material_grade or None
            if image:
                part.image = image
            try:
                part.save()
            except IntegrityError:
                messages.error(
                    request,
                    "Duplicate entry detected. Please check Part No + Customer Part No.",
                )
                return redirect("part_master_page")

            messages.success(
                request, f"Part '{part.part_no}' has been {action} successfully!"
            )
            return redirect("part_master_page")

        # 🔹 List
        parts = Specpartmaster.objects.filter(**master_filter).order_by("-id")

        return render(
            request,
            "metallurgy/spec_partno_master.html",
            {
                "parts": parts,
                "surface_scales": surface_scales,
                "core_scales": core_scales,
                "ecd_scales": ecd_scales,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to part_master_page")
    logout(request)
    return redirect("signin")


def delete_part_master(request, spec_id):
    """Delete a part from the master list."""
    part = Specpartmaster.objects.get(id=spec_id)
    part_no = part.part_no
    part.delete()
    messages.success(request, f"Part {part_no} has been deleted successfully!")
    return redirect("part_master_page")


def process_master_page(request):
    """View and manage the process master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            process_id = request.POST.get("process_id")
            process_name = request.POST.get("process_name", "").strip()

            if not process_name:
                messages.error(request, "Process name is required!")
                return redirect("process_master_page")

            # 🔹 Duplicate check
            existing_qs = ProcessMaster.objects.filter(
                **plant_filter,
                process_name__iexact=process_name,
            )

            if process_id:
                existing_qs = existing_qs.exclude(id=process_id)

            if existing_qs.exists():
                messages.error(
                    request, f"Process '{process_name}' already exists for this plant!"
                )
                return redirect("process_master_page")

            if process_id:
                process = get_object_or_404(
                    ProcessMaster,
                    id=process_id,
                    **plant_filter,
                )
                process.process_name = process_name
                process.division = division_obj
                process.save()
                messages.success(request, "Process updated successfully!")

            else:
                try:
                    ProcessMaster.objects.create(
                        plant=plant_obj,
                        process_name=process_name,
                        division=division_obj,
                    )
                    messages.success(request, "Process created successfully!")
                except IntegrityError:
                    messages.error(request, "Process already exists for this plant!")

            return redirect("process_master_page")

        # 🔹 List
        processes = ProcessMaster.objects.filter(**plant_filter).order_by("-id")

        return render(
            request,
            "metallurgy/process_master.html",
            {"processes": processes},
        )

    # 🔹 Unauthorized
    AssetLogs.log(request, "2", "Unauthorized access to process_master_page")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def delete_process_master(request, process_id):
    """Delete a process within the user's plant/division scope (POST only)."""
    if request.method != "POST":
        messages.error(request, "Delete must use a confirmed form action.")
        return redirect("process_master_page")

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        AssetLogs.log(request, "2", "Unauthorized access to delete_process_master")
        logout(request)
        return redirect("signin")

    plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
    if not plant_obj:
        return redirect("select_plant")
    if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
        messages.error(request, "Please select division.")
        return redirect("select_plant")
    plant_filter = build_filter(plant_obj, plant_code, division_obj)

    process = ProcessMaster.objects.filter(id=process_id, **plant_filter).first()
    if not process:
        messages.error(
            request,
            "Process not found, already deleted, or not in your current plant/division scope.",
        )
        return redirect("process_master_page")

    process_name = process.process_name
    process.delete()
    messages.success(request, f"Process {process_name} has been deleted successfully!")
    return redirect("process_master_page")


def vendor_master_page(request):
    """View and manage the vendor master list for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            vendor_id = request.POST.get("vendor_id")
            vendor_name = request.POST.get("vendor_name")

            if vendor_id:
                vendor = get_object_or_404(VendorMaster, id=vendor_id, **plant_filter)
                vendor.vendor_name = vendor_name
                vendor.division = division_obj
                vendor.save()
                messages.success(request, "Vendor updated successfully!")
            else:
                try:
                    VendorMaster.objects.create(
                        plant=plant_obj,
                        division=division_obj,
                        vendor_name=vendor_name,
                    )
                    messages.success(request, "Vendor created successfully!")
                except IntegrityError:
                    messages.error(request, "Vendor already exists for this plant!")
            return redirect("vendor_master_page")

        vendors = VendorMaster.objects.filter(**plant_filter).order_by("-id")
        return render(request, "metallurgy/vendor_master.html", {"vendors": vendors})

    AssetLogs.log(request, "2", "Unauthorized access to vendor_master_page")
    logout(request)
    return redirect("signin")


def delete_vendor_master(request, vendor_id):
    """Delete a vendor from the master list."""
    vendor = VendorMaster.objects.get(id=vendor_id)
    vendor_name = vendor.vendor_name
    vendor.delete()
    messages.success(request, f"Vendor {vendor_name} has been deleted successfully!")
    return redirect("vendor_master_page")


def inhouse_master_page(request):
    """View and manage the in-house master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        # 🔹 Create / Update logic
        if request.method == "POST":
            inhouse_id = request.POST.get("inhouse_id")
            inhouse_name = request.POST.get("inhouse_name")

            if inhouse_id:
                # Update
                inhouse = get_object_or_404(
                    InhouseMaster, id=inhouse_id, **plant_filter
                )
                inhouse.inhouse_name = inhouse_name
                inhouse.division = division_obj
                inhouse.save()
                messages.success(request, "In-house location updated successfully!")
            else:
                # Create
                try:
                    InhouseMaster.objects.create(
                        plant=plant_obj,
                        inhouse_name=inhouse_name,
                        division=division_obj,
                    )
                    messages.success(request, "In-house location created successfully!")
                except IntegrityError:
                    messages.error(
                        request,
                        "In-house location already exists for this plant!",
                    )

            return redirect("inhouse_master_page")

        # 🔹 Fetch list
        inhouses = InhouseMaster.objects.filter(**plant_filter).order_by("-id")

        return render(
            request,
            "metallurgy/inhouse_master.html",
            {"inhouses": inhouses},
        )

    # 🔹 Unauthorized access
    AssetLogs.log(request, "2", "Unauthorized access to inhouse_master_page")
    logout(request)
    return redirect("signin")


def delete_inhouse_master(request, inhouse_id):
    """Delete an in-house location from the master list."""
    inhouse = InhouseMaster.objects.get(id=inhouse_id)
    inhouse_name = inhouse.inhouse_name
    inhouse.delete()
    messages.success(
        request, f"In-house location {inhouse_name} has been deleted successfully!"
    )
    return redirect("inhouse_master_page")


def user_master_page(request):
    """View and manage metallurgy approval user master records."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            user_id = request.POST.get("user_id")
            employee_no = request.POST.get("employee_no", "").strip().upper()
            employee_name = request.POST.get("employee_name", "").strip().upper()
            is_active = request.POST.get("is_active") == "on"

            if not employee_no or not employee_name:
                messages.error(request, "Employee No and Employee Name are required!")
                return redirect("metallurgy_user_master_page")

            existing_qs = MetallurgyUserMaster.objects.filter(
                **plant_filter,
                employee_no__iexact=employee_no,
            )
            if user_id:
                existing_qs = existing_qs.exclude(id=user_id)
            if existing_qs.exists():
                messages.error(
                    request,
                    f"Employee No '{employee_no}' already exists for this plant!",
                )
                return redirect("metallurgy_user_master_page")

            if user_id:
                user_master = get_object_or_404(
                    MetallurgyUserMaster, id=user_id, **plant_filter
                )
                user_master.employee_no = employee_no
                user_master.employee_name = employee_name
                user_master.is_active = is_active
                user_master.division = division_obj

                user_master.save()
                messages.success(request, "Approval user updated successfully!")
            else:
                MetallurgyUserMaster.objects.create(
                    plant=plant_obj,
                    division=division_obj,
                    employee_no=employee_no,
                    employee_name=employee_name,
                    is_active=is_active,
                )
                messages.success(request, "Approval user created successfully!")

            return redirect("metallurgy_user_master_page")

        approval_users = MetallurgyUserMaster.objects.filter(**plant_filter).order_by(
            "-created_at"
        )
        edit_user = None
        edit_id = request.GET.get("edit")
        if edit_id:
            edit_user = get_object_or_404(
                MetallurgyUserMaster, id=edit_id, **plant_filter
            )
        return render(
            request,
            "metallurgy/user_master.html",
            {"approval_users": approval_users, "edit_user": edit_user},
        )

    AssetLogs.log(request, "2", "Unauthorized access to user_master_page")
    logout(request)
    return redirect("signin")


def delete_user_master(request, user_id):
    """Delete a metallurgy approval user from master list."""
    user_master = MetallurgyUserMaster.objects.get(id=user_id)
    emp_display = f"{user_master.employee_no} - {user_master.employee_name}"
    user_master.delete()
    messages.success(request, f"Approval user {emp_display} deleted successfully!")
    return redirect("metallurgy_user_master_page")
