"""Views for asset creation, editing, viewing, and deletion."""

import traceback
import qrcode
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.http import JsonResponse
from Accounts.models import Employee
from ..models import Asset, AssetLogs, MachineFile


@login_required(login_url="signin")
def asset_list(request):
    """List assets and handle asset + document creation."""

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        logout(request)
        return redirect("signin")

    if request.method == "POST":
        try:
            # ---------- CREATE ASSET ----------
            asset = Asset.objects.create(
                machine_id=request.POST.get("machine_id"),
                machine_type=request.POST.get("machine_type"),
                install_date=request.POST.get("install_date"),
                maint_date=request.POST.get("maint_date"),
                maintenance_date=request.POST.get("maintenance_date"),
                min_power=request.POST.get("min_power"),
                max_power=request.POST.get("max_power"),
                operator_id=request.POST.get("operator_id"),
                machine_model_no=request.POST.get("machine_model_no"),
            )

            # ---------- FILE UPLOAD ----------
            files = request.FILES.getlist("documents")
            for f in files:
                MachineFile.objects.create(asset=asset, file=f)

            AssetLogs.log(
                request,
                "0",
                f"Asset {asset.machine_id} created with {len(files)} document(s)",
            )

            messages.success(request, "Asset created successfully.")
            return redirect("asset_list")

        except Exception:
            AssetLogs.log(
                request,
                "2",
                f"Error creating asset: {traceback.format_exc()}",
            )
            messages.error(request, "Error while creating asset.")

    assets = Asset.objects.all().order_by("-install_date")
    return render(
        request,
        "machine_asset/addasset.html",
        {
            "assets": assets,
            "page_title": "Assets",
        },
    )


@login_required(login_url="signin")
def view_asset(request, asset_id):
    """View details of a specific asset."""
    asset = get_object_or_404(Asset, pk=asset_id)
    return render(
        request,
        "machine_asset/viewasset.html",
        {
            "asset": asset,
            "files": asset.files.all(),
            "page_title": "View Asset",
        },
    )


@login_required(login_url="signin")
def edit_asset(request, asset_id):
    """Edit an existing asset."""

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        logout(request)
        return redirect("signin")

    asset = get_object_or_404(Asset, pk=asset_id)

    if request.method == "POST":
        asset.machine_id = request.POST.get("machine_id")
        asset.machine_type = request.POST.get("machine_type")
        asset.install_date = request.POST.get("install_date")
        asset.maint_date = request.POST.get("maint_date")
        asset.maintenance_date = request.POST.get("maintenance_date")
        asset.min_power = request.POST.get("min_power")
        asset.max_power = request.POST.get("max_power")
        asset.operator_id = request.POST.get("operator_id")
        asset.machine_model_no = request.POST.get("machine_model_no")
        asset.save()

        messages.success(request, "Asset updated successfully.")
        return redirect("asset_list")

    return render(
        request,
        "machine_asset/editasset.html",
        {
            "asset": asset,
            "page_title": "Edit Asset",
        },
    )


@login_required(login_url="signin")
def delete_asset(request, asset_id):
    """Delete an asset and its files."""
    asset = get_object_or_404(Asset, pk=asset_id)
    asset.delete()

    AssetLogs.log(request, "1", f"Asset {asset.machine_id} deleted")
    messages.success(request, "Asset deleted successfully.")

    return redirect("asset_list")


def asset_files(request, asset_id):
    asset = get_object_or_404(Asset, id=asset_id)

    files = asset.files.all()

    data = {
        "files": [
            {
                "name": f.file.name.split("/")[-1],
                "url": f.file.url,
            }
            for f in files
        ]
    }

    return JsonResponse(data)


def asset_qr_view(request, asset_id):
    asset = get_object_or_404(Asset, id=asset_id)

    return render(
        request,
        "machine_asset/asset_qr_view.html",
        {
            "asset": asset,
            "files": asset.files.all(),
        },
    )
