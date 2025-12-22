"""Views for asset creation, editing, viewing, and deletion."""

import re
import traceback
import qrcode
from io import BytesIO
from django.core.files import File
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from Accounts.models import Employee

from ..models import Asset, AssetLogs


@login_required(login_url="signin")
def asset_list(request):
    """Display and add assets."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b"]:
        if request.method == "POST":
            machine_id = request.POST.get("machine_id")
            machine_type = request.POST.get("machine_type")
            install_date = request.POST.get("install_date")
            maint_date = request.POST.get("maint_date")
            maintenance_date = request.POST.get("maintenance_date")
            min_power = request.POST.get("min_power")
            max_power = request.POST.get("max_power")

            if not min_power or not max_power:
                return render(
                    request,
                    "machine_asset/addasset.html",
                    {
                        "assets": Asset.objects.all(),
                        "error": "Min and Max power are required.",
                    },
                )

            asset = Asset(
                machine_id=machine_id,
                machine_type=machine_type,
                install_date=install_date,
                maint_date=maint_date,
                maintenance_date=maintenance_date,
                min_power=min_power,
                max_power=max_power,
            )

            # Generate QR code
            qr_img = qrcode.make(machine_id)
            buffer = BytesIO()
            qr_img.save(buffer, format="PNG")
            asset.qr_code.save(f"{machine_id}_qr.png", File(buffer), save=False)

            try:
                asset.save()
                AssetLogs.log(request, "0", f"Asset {machine_id} created.")
            except:
                AssetLogs.log(
                    request,
                    "2",
                    f"Error creating asset {machine_id}: {traceback.format_exc()}",
                )

            return redirect("asset_list")

        assets = Asset.objects.all()
        return render(
            request,
            "machine_asset/addasset.html",
            {"assets": assets, "page_title": "Assets"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def view_asset(request, asset_id):
    """View details of a specific asset."""
    asset = get_object_or_404(Asset, pk=asset_id)
    return render(
        request,
        "machine_asset/viewasset.html",
        {"asset": asset, "page_title": "Assets"},
    )


@login_required(login_url="signin")
def edit_asset(request, asset_id):
    """Edit an existing asset."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b"]:
        asset = get_object_or_404(Asset, pk=asset_id)

        if request.method == "POST":
            asset.machine_id = request.POST["machine_id"]
            asset.machine_type = request.POST["machine_type"]
            asset.install_date = request.POST["install_date"]
            asset.maint_date = request.POST["maint_date"]
            asset.maintenance_date = request.POST.get("maintenance_date")
            asset.min_power = request.POST["min_power"]
            asset.max_power = request.POST["max_power"]
            asset.save()
            return redirect("asset_list")

        return render(
            request,
            "machine_asset/editasset.html",
            {"asset": asset, "page_title": "Assets"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def delete_asset(request, asset_id):
    """Delete an asset."""
    asset = get_object_or_404(Asset, pk=asset_id)
    asset.delete()
    return redirect("asset_list")
