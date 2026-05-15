"""Views for managing vendor master, including adding, editing, and deleting vendors."""

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from Core.utils.createLog import CreateLog
from Accounts.models import Division, Employee, Plant
from ...models.extra import AssetLogs
from ...models.instruments import Vendordetails

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def vendor_details_page(request):
    """View to manage vendor master entries (add/edit/delete)."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        if request.method == "POST":
            vendor_codes = [
                code.strip().upper()
                for code in request.POST.getlist("vendor_code")
                if code.strip()
            ]
            vendor_name = request.POST.get("vendor_name", "").strip().upper()

            if not vendor_codes or not vendor_name:
                messages.error(request, "Vendor code and vendor name are required.")
                return redirect("vendor_details_page")

            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                selected_division = request.session.get("selected_division")
                if not selected_division:
                    messages.error(request, "Please select a division.")
                    return redirect("select_plant")
                division = Division.objects.get(code=selected_division)

            existing_codes = list(
                Vendordetails.objects.filter(vendor_code__in=vendor_codes).values_list(
                    "vendor_code", flat=True
                )
            )
            if existing_codes:
                messages.error(
                    request,
                    "Vendor code(s) already exist: %s" % ", ".join(existing_codes),
                )
                return redirect("vendor_details_page")

            created_codes = []
            for vendor_code in vendor_codes:
                Vendordetails.objects.create(
                    vendor_code=vendor_code,
                    vendor_name=vendor_name,
                    plant=plant,
                    division=division,
                )
                created_codes.append(vendor_code)

            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Vendor(s) added: {', '.join(created_codes)} - {vendor_name}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            messages.success(request, "Vendor(s) added successfully!")
            return redirect("vendor_details_page")

        vendors = Vendordetails.objects.filter(**plant_filter).order_by("vendor_code")

        return render(
            request,
            "instrumentcalib/add_vendor.html",
            {
                "page_title": "Vendor Master",
                "vendors": vendors,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to vendor_details_page")
    return redirect("signin")


@login_required(login_url="signin")
def edit_vendor_details(request, pk):
    """View to edit an existing vendor."""
    if request.method == "POST":
        employee = Employee.objects.get(employee_code=request.user)
        vendor = get_object_or_404(Vendordetails, pk=pk)

        vendor_name = request.POST.get("vendor_name", "").strip().upper()

        if not vendor_name:
            return JsonResponse({"error": "Vendor name is required"}, status=400)

        vendor.vendor_name = vendor_name
        vendor.save()

        try:
            CreateLog(
                request,
                "INFO",
                f"Vendor updated: {vendor.vendor_code} - {vendor_name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required(login_url="signin")
def delete_vendor_details(request, pk):
    """View to delete a vendor."""
    if request.method == "POST":
        vendor = get_object_or_404(Vendordetails, pk=pk)
        vendor_code = vendor.vendor_code
        vendor.delete()

        try:
            CreateLog(
                request,
                "INFO",
                f"Vendor deleted: {vendor_code}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)
