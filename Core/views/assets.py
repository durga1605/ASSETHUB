"""Views for asset creation, editing, viewing, and deletion."""

import time
import traceback

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Employee
from Core.models.asset import Asset, AssetDetail, MachineFieldMaster, MachineFile
from Core.models.extra import AssetLogs


@login_required(login_url="signin")
def asset_list(request):
    """List assets and handle asset + document creation."""

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        logout(request)
        return redirect("signin")

    fields = MachineFieldMaster.objects.filter(is_active=True)
    if request.method == "POST":
        try:
            # =====================================================
            # 1️⃣ CREATE ASSET (LOCAL DB)
            # =====================================================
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
            keys = request.POST.getlist("key[]")
            values = request.POST.getlist("value[]")
            for k, v in zip(keys, values):
                if k and v:
                    AssetDetail.objects.create(asset=asset, key=k, value=v)
            # =====================================================
            # 2️⃣ CREATE KNOWLEDGE COLLECTION (API)
            # =====================================================
            headers_json = {
                "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
                "Content-Type": "application/json",
            }

            create_collection_url = (
                f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/create"
            )

            payload = {
                "name": f"Asset-{asset.machine_id}",
                "description": f"Knowledge base for asset {asset.machine_id}",
            }

            resp = requests.post(
                create_collection_url, headers=headers_json, json=payload, timeout=10
            )
            resp.raise_for_status()

            collection_id = resp.json().get("id")
            print(f"Created collection ID: {collection_id}")

            # ✅ Update without triggering save() again
            Asset.objects.filter(id=asset.id).update(collection_id=collection_id)

            # =====================================================
            # 3️⃣ UPLOAD FILES
            # =====================================================
            headers_file = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}

            files = request.FILES.getlist("documents")

            for file in files:
                # ---------- Upload file ----------
                upload_resp = requests.post(
                    f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                    headers=headers_file,
                    files={"file": (file.id, file.file, file.content_type)},
                    timeout=10,
                )
                upload_resp.raise_for_status()

                file_id = upload_resp.json().get("id")
                print(f"Uploaded file ID: {file_id}")

                # =================================================
                # 4️⃣ CHECK FILE STATUS
                # =================================================
                status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"

                start_time = time.time()
                timeout_seconds = 10  # max wait time

                while True:
                    status_resp = requests.get(
                        status_url, headers=headers_file, timeout=10
                    )
                    status_resp.raise_for_status()

                    status = status_resp.json()["data"]["status"]

                    if status == "processed":
                        break

                    if time.time() - start_time > timeout_seconds:
                        raise TimeoutError("File processing timeout")

                    # very small delay (optional, non-blocking alternative preferred)
                    time.sleep(10)  # nosemgrep

                # =================================================
                # 5️⃣ ADD FILE TO COLLECTION
                # =================================================

                add_file_url = (
                    f"{settings.RPT_API_BASE_URL}"
                    f"/api/v1/knowledge/{collection_id}/file/add"
                )

                headers_add = {
                    "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
                    "Content-Type": "application/json",
                }

                payload = {"file_id": file_id}

                add_resp = requests.post(
                    add_file_url,
                    headers=headers_add,
                    json=payload,
                    timeout=10,
                )

                # 👇 Handle "empty content" gracefully
                if (
                    add_resp.status_code == 400
                    and "content provided is empty" in add_resp.text.lower()
                ):
                    print(
                        f"Skipping knowledge attach for file {file.id} (no extractable content)"
                    )
                else:
                    add_resp.raise_for_status()
                    print(f"Added file {file_id} to collection {collection_id}")

                # =================================================
                # 6️⃣ SAVE FILE LOCALLY (FIXED)
                # =================================================
                MachineFile.objects.create(
                    asset=asset,
                    file=file,
                    file_id=file_id,
                )

            # =====================================================
            # 7️⃣ LOG + RESPONSE
            # =====================================================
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
            "fields": fields,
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
    """Edit asset + upload new documents safely"""

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        logout(request)
        return redirect("signin")

    asset = get_object_or_404(Asset, pk=asset_id)

    if request.method == "POST":

        # --------------------
        # Update asset fields
        # --------------------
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

        if not asset.collection_id:
            messages.error(request, "Knowledge collection missing.")
            return redirect("edit_asset", asset.id)

        headers = {
            "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        }

        new_files = request.FILES.getlist("documents")

        for file in new_files:
            # 1️⃣ Upload file
            upload_resp = requests.post(
                f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                headers=headers,
                files={"file": (file.name, file.file, file.content_type)},
                timeout=10,
            )
            upload_resp.raise_for_status()

            file_id = upload_resp.json()["id"]

            # 2️⃣ Attach to collection (SAFE)
            attach_resp = requests.post(
                f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/{asset.collection_id}/file/add",
                headers={**headers, "Content-Type": "application/json"},
                json={"file_id": file_id},
                timeout=10,
            )

            if (
                attach_resp.status_code == 400
                and "content provided is empty" in attach_resp.text.lower()
            ):
                print(
                    f"⚠️ Skipping knowledge attach for {file.name} "
                    f"(no extractable content)"
                )
            else:
                attach_resp.raise_for_status()
                print(f"✅ File {file.name} added to collection {asset.collection_id}")

            # 3️⃣ Save locally ALWAYS
            MachineFile.objects.create(
                asset=asset,
                file=file,
                file_id=file_id,
            )

        messages.success(request, "Asset updated successfully.")
        return redirect("edit_asset", asset.id)

    return render(
        request,
        "machine_asset/editasset.html",
        {"asset": asset},
    )


@login_required(login_url="signin")
def delete_asset(request, asset_id):
    """Delete an asset and its files."""
    asset = get_object_or_404(Asset, pk=asset_id)
    asset.delete()

    AssetLogs.log(request, "1", f"Asset {asset.machine_id} deleted")
    messages.success(request, "Asset deleted successfully.")

    return redirect("asset_list")


@login_required(login_url="signin")
def asset_files(request, asset_id):
    """AJAX view to fetch files for a specific asset."""
    asset = get_object_or_404(Asset, id=asset_id)

    return JsonResponse(
        {
            "files": [
                {
                    "id": f.id,
                    "name": f.file.name.split("/")[-1],
                    "url": f.file.url,
                }
                for f in asset.files.all()
            ]
        }
    )


def asset_qr_view(request, asset_id):
    """View to display asset details in a QR code format."""
    asset = get_object_or_404(Asset, id=asset_id)

    return render(
        request,
        "machine_asset/asset_qr_view.html",
        {
            "asset": asset,
            "files": asset.files.all(),
        },
    )


@login_required(login_url="signin")
def delete_asset_file(request, file_id):
    """Delete uploaded document from API + DB"""

    file_obj = get_object_or_404(MachineFile, id=file_id)

    headers = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
    }

    url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_obj.file_id}"
    resp = requests.delete(url, headers=headers, timeout=10)

    print("Delete API status:", resp.status_code)

    if resp.status_code not in [200, 204]:
        return JsonResponse({"error": "Failed to delete file"}, status=400)

    file_obj.file.delete(save=False)
    file_obj.delete()

    return JsonResponse({"success": True})
