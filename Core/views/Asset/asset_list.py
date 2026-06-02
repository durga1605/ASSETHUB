"""Django views for machine master management, including creation"""

from io import BytesIO
import qrcode
from django.core.files.base import ContentFile
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import logout
from django.urls import reverse

from django.shortcuts import render, redirect, get_object_or_404
from Accounts.models import Employee
from ...models.extra import AssetLogs

from ...models.asset import (
    MachineMaster,
    MachineMasterDetail,
)


def _resolve_plant_filter(employee, user_role, selected_plant):
    """Return plant filter by role/session. Role 2 uses selected plant."""
    if user_role == "2":
        if not selected_plant:
            return None
        return {"plant__code": selected_plant}
    return {"plant": employee.plant}


def machine_qr_view(request, pk):
    """Display QR code view for a machine using its UIN."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_filter = _resolve_plant_filter(employee, user_role, selected_plant)
        if not plant_filter:
            return redirect("select_plant")
        master = get_object_or_404(MachineMaster, pk=pk)

        # 🔑 Get UIN from details
        uin_obj = (
            master.details.filter(**plant_filter, key__iexact="uin")
            .exclude(value__isnull=True)
            .exclude(value="")
            .first()
        )

        if not uin_obj:
            return HttpResponse("UIN not found", status=400)

        uin_no = uin_obj.value.strip()

        # ✅ Generate QR only once (with UIN text)
        if not master.qr_code:
            qr = qrcode.make(uin_no)
            buffer = BytesIO()
            qr.save(buffer, format="PNG")

            master.qr_code.save(
                f"{uin_no}.png",
                ContentFile(buffer.getvalue()),
                save=True,
            )

        return render(
            request,
            "mbd_machine/qr_view.html",
            {
                "master": master,
                "uin_no": uin_no,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
    logout(request)
    return redirect("signin")


def machine_web_view(request, pk):
    """Display machine details in a web view format."""
    master = get_object_or_404(MachineMaster, pk=pk)

    return render(
        request,
        "mbd_machine/pdf_template.html",
        {"master": master},
    )


@login_required(login_url="signin")
def machine_master_list(request):
    """Display a list of machine masters with their details and QR codes."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_filter = _resolve_plant_filter(employee, user_role, selected_plant)
        if not plant_filter:
            return redirect("select_plant")
        data = []

        masters = MachineMaster.objects.prefetch_related("details").filter(
            **plant_filter
        )

        for m in masters:
            uin_obj = (
                m.details.filter(key__icontains="uin")
                .exclude(value__isnull=True)
                .exclude(value="")
                .first()
            )

            # ❌ Skip machines without UIN
            if not uin_obj:
                continue

            data.append(
                {
                    "id": m.id,
                    "uin": uin_obj.value,
                    "machine_name": m.machine_name,
                    "machine_type": m.machine_type,
                    "machine_unique_id": m.machine_unique_id,
                    "created_at": m.created_at,
                    "qr_url": m.qr_code.url if m.qr_code else "",
                }
            )

        return render(
            request,
            "mbd_machine/machine_list.html",
            {"data": data},
        )

    AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
    logout(request)
    return redirect("signin")


def machine_pdf_operator_view(request):
    """Display a QR code input form for machine operators to access machine details."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_filter = _resolve_plant_filter(employee, user_role, selected_plant)
        if not plant_filter:
            return redirect("select_plant")
        if request.method == "POST":
            machine_qr = request.POST.get("machineQR", "").strip()

            detail = (
                MachineMasterDetail.objects.select_related("master")
                .filter(**plant_filter, key__icontains="uin", value=machine_qr)
                .first()
            )

            if not detail:
                return render(
                    request,
                    "mbd_machine/machine_operator_qr.html",
                    {"error": "Invalid Machine QR / UIN"},
                )

            return redirect(reverse("machine_web_view", args=[detail.master.id]))

        return render(request, "mbd_machine/machine_operator_qr.html")

    AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
    logout(request)
    return redirect("signin")


@login_required
def check_machine_unique_id(request):
    """Check if machine_unique_id already exists for the plant."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    machine_id = request.GET.get("machine_id", "").strip().upper()

    if not machine_id:
        return JsonResponse({"exists": False})

    # Use correct plant filter based on user role
    if user_role == "2" and selected_plant:
        plant_filter = {"plant__code": selected_plant}
    else:
        plant_filter = {"plant": employee.plant}

    exists = MachineMaster.objects.filter(
        **plant_filter, machine_unique_id=machine_id
    ).exists()

    return JsonResponse({"exists": exists})
