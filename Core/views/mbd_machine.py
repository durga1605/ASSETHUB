from django.shortcuts import render, redirect, get_object_or_404
from ..models import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
    AssetLogs,
    MachineServiceHistory,
)
from Core.utils.createLog import CreateLog
from Accounts.models import Employee, Plant, SapPlant
import qrcode
import requests
import time
import traceback
from django.core.files.base import ContentFile
from django.contrib.auth.decorators import login_required
from io import BytesIO
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import logout
from django.contrib import messages
from django.urls import reverse
from django.conf import settings
from django.db import transaction
from django.core.files import File


@login_required(login_url="signin")
def create_machine_master(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}

        doc_types = [
            ("manual", "Machine Manual"),
            ("jh", "JH Sheet"),
            ("validation", "Mfg Validation Report"),
            ("spares", "Critical Spares List"),
            ("pm", "PM Check List"),
            ("sop", "SOPs"),
            ("photo", "Machine Photos"),
            ("video", "Machine Videos"),
        ]

        fields = MachineFieldMaster.objects.filter(**plant_filter, is_active=True)
        plant_options = Plant.objects.all().order_by("name")
        selected_plant_code = (
            selected_plant
            if selected_plant
            else employee.plant.code if employee.plant else ""
        )
        sap_equipments = []
        try:
            sap_plant = SapPlant.objects.filter(**plant_filter).first()
            print("SAP Plant:", sap_plant)
            if sap_plant:

                url = settings.SFQA_BAPI

                payload = {
                    "bapi": "ZBAPI_EQUIPMENT_DETAILS",
                    "Client": "RPS",
                    "params": {
                        "LV_PLANT": sap_plant.code,
                        "DATE_CHECK": {
                            "FROM_DATE": "20250801",
                            "TO_DATE": "20250831",
                        },
                        "LV_FLAG": "D",
                    },
                }

                headers = {"Content-Type": "application/json"}

                response = requests.post(url, json=payload, headers=headers, timeout=10)
                print("SAP Response Status:", response.status_code)
                data = response.json()

                pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])

                sap_equipments = sorted(
                    {
                        item.get("EQUIPMENT")
                        for item in pm_breakdown
                        if item.get("EQUIPMENT")
                    }
                )

                sap_equipments.sort()

            else:
                messages.error(request, "SAP plant mapping not found.")

        except Exception:
            print("SAP Error:", traceback.format_exc())
        if request.method == "POST":

            try:

                with transaction.atomic():

                    file_upload_success = True
                    collection_created = False
                    files_attached = True

                    # =====================================================
                    # 1️⃣ CREATE MACHINE MASTER (LOCAL DB)
                    # =====================================================

                    machine_name = request.POST.get("machine_name", "").strip().upper()
                    machine_select = request.POST.get("machine_unique_id")
                    machine_manual = request.POST.get("machine_manual")

                    if machine_select and machine_manual:
                        messages.error(
                            request, "Select equipment OR enter manually, not both."
                        )
                        return redirect(request.path)

                    if not machine_select and not machine_manual:
                        messages.error(request, "Equipment is required.")
                        return redirect(request.path)

                    machine_id = machine_select if machine_select else machine_manual
                    machine_id = machine_id.strip().upper()

                    assigned_plant_code = request.POST.get("assigned_plant")
                    assigned_plant = None
                    if assigned_plant_code:
                        try:
                            assigned_plant = Plant.objects.get(code=assigned_plant_code)
                        except Plant.DoesNotExist:
                            messages.error(request, "Selected plant is invalid.")
                            return redirect(request.path)
                    else:
                        assigned_plant = employee.plant

                    # Check for duplicate machine_unique_id under selected plant
                    duplicate_filter = {"plant": assigned_plant}
                    if MachineMaster.objects.filter(
                        **duplicate_filter, machine_unique_id=machine_id
                    ).exists():
                        context = {
                            "fields": fields,
                            "doc_types": doc_types,
                            "sap_equipments": sap_equipments,
                            "plant_options": plant_options,
                            "selected_plant_code": (
                                assigned_plant.code
                                if assigned_plant
                                else selected_plant_code
                            ),
                            "duplicate_error": True,
                        }
                        return render(
                            request, "mbd_machine/machine_master.html", context
                        )

                    installation_date = request.POST.get("installation_date")

                    keys = request.POST.getlist("key[]")
                    values = request.POST.getlist("value[]")

                    master = MachineMaster.objects.create(
                        plant=assigned_plant,
                        machine_name=machine_name,
                        machine_unique_id=machine_id,
                        installation_date=installation_date,
                    )

                    qr_data = f"MACHINE:{master.machine_unique_id}"

                    qr = qrcode.make(qr_data)

                    buffer = BytesIO()
                    qr.save(buffer, format="PNG")

                    file_name = f"machine_{master.machine_unique_id}.png"

                    master.qr_code.save(file_name, File(buffer), save=True)

                    try:
                        sap_plant = SapPlant.objects.filter(
                            plant=assigned_plant
                        ).first()
                        if not sap_plant:
                            print(
                                f"No SAP plant mapping for {assigned_plant.code if assigned_plant else 'N/A'}, skipping service history sync"
                            )
                        else:
                            url = settings.SFQA_BAPI
                            payload = {
                                "bapi": "ZBAPI_EQUIPMENT_DETAILS",
                                "Client": settings.SFQA_BAPI_CLIENT,
                                "params": {
                                    "LV_PLANT": sap_plant.code,
                                    "DATE_CHECK": {
                                        "FROM_DATE": "20250801",
                                        "TO_DATE": "20250831",
                                    },
                                    "LV_FLAG": "D",
                                },
                            }
                            headers = {"Content-Type": "application/json"}
                            response = requests.post(
                                url, json=payload, headers=headers, timeout=10
                            )
                            response.raise_for_status()
                            data = response.json()
                            pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])
                            print(f"PM Breakdown entries from SAP: {len(pm_breakdown)}")

                            for item in pm_breakdown:
                                if item.get("EQUIPMENT") == machine_id:
                                    # Get Plant object from code
                                    plant_code = item.get("WERKS")
                                    if plant_code:
                                        plant_obj = Plant.objects.filter(
                                            code=plant_code
                                        ).first()
                                        if plant_obj:
                                            MachineServiceHistory.objects.create(
                                                machine=master,
                                                plant=plant_obj,
                                                notification=item.get(
                                                    "NOTIFICATION_NO"
                                                ),
                                                equipment=item.get("EQUIPMENT"),
                                                equipment_description=item.get(
                                                    "EQUIPMENT_DESC"
                                                ),
                                                problem=item.get("NOTIFICATION_DESC"),
                                                work_center=item.get("WORK_CENTER"),
                                                start_date=item.get("START_DATE"),
                                                start_time=item.get("START_TIME"),
                                                end_date=item.get("END_DATE"),
                                                end_time=item.get("END_TIME"),
                                                downtime=item.get("DOWNTIME"),
                                                status=item.get("SYSTEM_STATUS"),
                                            )
                                        else:
                                            print(
                                                f"Warning: Plant code {plant_code} not found in local DB, skipping service history entry"
                                            )
                    except Exception as e:
                        print(f"SAP sync error (non-fatal): {e}")
                        AssetLogs.log(
                            request,
                            "2",
                            f"SAP service history sync failed for machine {machine_id} | Error: {str(e)}",
                        )
                    for k, v in zip(keys, values):
                        if k and v:
                            MachineMasterDetail.objects.create(
                                plant=assigned_plant, master=master, key=k, value=v
                            )

                    # =====================================================
                    # 2️⃣ UPLOAD FILES FIRST (NO COLLECTION YET)
                    # =====================================================

                    headers_file = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}

                    uploaded_files = []

                    for doc_key, _ in doc_types:
                        files = request.FILES.getlist(doc_key)
                        for file in files:
                            try:
                                # Validate file before upload
                                content_type = file.content_type
                                file_size = file.size
                                print(
                                    f"Uploading {file.name} ({content_type}, {file_size} bytes)"
                                )

                                upload_resp = requests.post(
                                    f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                                    headers=headers_file,
                                    files={
                                        "file": (
                                            file.name,
                                            file.file,
                                            content_type,
                                        )
                                    },
                                    timeout=10,
                                )
                                upload_resp.raise_for_status()
                                upload_data = upload_resp.json()
                                file_id = upload_data.get("id")
                                print(
                                    f"RPT upload success: {file.name} -> ID: {file_id}"
                                )

                                MachineDocument.objects.create(
                                    plant=assigned_plant,
                                    master=master,
                                    doc_type=doc_key,
                                    file=file,
                                    file_id=file_id,
                                )

                                status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
                                print(f"Checking status for file_id: {file_id}")
                                for attempt in range(5):
                                    try:
                                        status_resp = requests.get(
                                            status_url, headers=headers_file, timeout=10
                                        )
                                        status_resp.raise_for_status()
                                        status_data = status_resp.json()
                                        status = status_data.get("data", {}).get(
                                            "status", ""
                                        )
                                        print(f"Attempt {attempt + 1}: File {file_id} status = {status}")
                                        if status in ["processed", "completed"]:
                                            uploaded_files.append(file_id)
                                            print(f"File {file_id} added to uploaded_files list")
                                            break
                                        time.sleep(1)
                                    except Exception as e:
                                        print(f"Status check error: {e}")
                                        time.sleep(1)
                                else:
                                    print(
                                        f"Warning: File {file.name} did not reach processed status in time"
                                    )

                            except requests.exceptions.RequestException as e:
                                print(f"RPT upload failed for {file.name}: {e}")
                                if hasattr(e, "response") and e.response is not None:
                                    print(
                                        f"RPT error response: {e.response.status_code} - {e.response.text}"
                                    )
                                file_upload_success = False
                                raise Exception(
                                    f"RPT server error uploading {file.name}: {str(e)}"
                                )

                    if not file_upload_success:
                        raise Exception("File upload failed")

                    # =====================================================
                    # 3️⃣ CREATE KNOWLEDGE COLLECTION
                    # =====================================================

                    headers_json = {
                        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
                        "Content-Type": "application/json",
                    }

                    create_collection_url = (
                        f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/create"
                    )

                    payload = {
                        "name": f"Machine-{master.id}",
                        "description": f"Knowledge base for machine {machine_name}",
                    }

                    resp = requests.post(
                        create_collection_url,
                        headers=headers_json,
                        json=payload,
                        timeout=10,
                    )

                    try:
                        resp.raise_for_status()
                    except requests.exceptions.RequestException as e:
                        AssetLogs.log(
                            request,
                            "2",
                            f"Collection creation failed for machine {machine_id} | Error: {str(e)}",
                        )
                        raise Exception("RPT server error. Cannot create collection.")
                    
                    print(f"Collection creation response: {resp.status_code} - {resp.text}")
                    
                    try:
                        collection_response = resp.json()
                        print(f"Collection response JSON: {collection_response}")
                        collection_id = collection_response.get("id")
                    except Exception as e:
                        print(f"Error parsing collection response: {e}")
                        raise Exception("Failed to parse collection response")

                    if not collection_id:
                        raise Exception("Collection ID not returned")

                    collection_created = True

                    print(
                        f"Created collection {collection_id} for machine {master.machine_name}"
                    )

                    master.collection_id = collection_id
                    master.save(update_fields=["collection_id"])

                    # =====================================================
                    # 4️⃣ ATTACH FILES TO COLLECTION
                    # =====================================================

                    add_file_url = (
                        f"{settings.RPT_API_BASE_URL}"
                        f"/api/v1/knowledge/{collection_id}/file/add"
                    )

                    headers_add = {
                        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
                        "Content-Type": "application/json",
                    }

                    for file_id in uploaded_files:
                        print(f"Attempting to attach file {file_id} to collection {collection_id}")
                        print(f"Add file URL: {add_file_url}")

                        add_resp = requests.post(
                            add_file_url,
                            headers=headers_add,
                            json={"file_id": file_id},
                            timeout=10,
                        )

                        print(f"Attach response status: {add_resp.status_code}")
                        print(f"Attach response text: {add_resp.text}")

                        if (
                            add_resp.status_code == 400
                            and "content provided is empty" in add_resp.text.lower()
                        ):
                            print(f"Skipping attach for {file_id} (empty)")
                        else:
                            try:
                                add_resp.raise_for_status()
                            except requests.exceptions.RequestException as e:
                                files_attached = False
                                print(f"Attach raise_for_status error: {e}")
                                raise Exception(
                                    f"Failed attaching file {file_id} to collection"
                                )

                            print(
                                f"Attached file {file_id} to collection {collection_id}"
                            )

                    if not (
                        file_upload_success and collection_created and files_attached
                    ):
                        raise Exception(
                            "Machine creation failed because file upload / collection / attach did not complete."
                        )

                    messages.success(request, "Machine Master created successfully.")

                    return redirect("machine_master_list")

            except Exception as e:

                AssetLogs.log(
                    request,
                    "2",
                    f"Machine master creation failed | Machine:{machine_id if 'machine_id' in locals() else 'Unknown'} | Error:{traceback.format_exc()}",
                )
                CreateLog(
                    request,
                    "2",
                    f"Machine master creation failed | Machine:{machine_id if 'machine_id' in locals() else 'Unknown'} | Error:{traceback.format_exc()}",
                )

                return render(
                    request,
                    "mbd_machine/machine_master.html",
                    {
                        "fields": fields,
                        "doc_types": doc_types,
                        "sap_equipments": sap_equipments,
                        "plant_options": plant_options,
                        "selected_plant_code": (
                            assigned_plant.code
                            if assigned_plant
                            else selected_plant_code
                        ),
                    },
                )
        return render(
            request,
            "mbd_machine/machine_master.html",
            {
                "fields": fields,
                "doc_types": doc_types,
                "sap_equipments": sap_equipments,
                "plant_options": plant_options,
                "selected_plant_code": selected_plant_code,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


def machine_qr_view(request, pk):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


def machine_web_view(request, pk):
    master = get_object_or_404(MachineMaster, pk=pk)

    return render(
        request,
        "mbd_machine/pdf_template.html",
        {"master": master},
    )


@login_required(login_url="signin")
def machine_master_list(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


def machine_pdf_operator_view(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


@login_required
def machine_edit(request, id):

    master = MachineMaster.objects.get(id=id)

    doc_types = [
        ("manual", "Machine Manual"),
        ("jh", "JH Sheet"),
        ("validation", "Mfg Validation Report"),
        ("spares", "Critical Spares List"),
        ("pm", "PM Check List"),
        ("sop", "SOPs"),
        ("photo", "Machine Photos"),
        ("video", "Machine Videos"),
    ]

    if request.method == "POST":

        try:
            print("\n================ MACHINE EDIT START ================\n")
            print("COLLECTION ID:", master.collection_id)

            # ==================================================
            # 1️⃣ UPDATE MASTER
            # ==================================================
            new_machine_unique_id = request.POST.get("machine_unique_id")
            if (
                MachineMaster.objects.filter(
                    plant=master.plant, machine_unique_id=new_machine_unique_id
                )
                .exclude(id=master.id)
                .exists()
            ):
                context = {
                    "master": master,
                    "doc_types": doc_types,
                    "duplicate_error": True,
                }
                return render(request, "mbd_machine/edit_master.html", context)

            master.machine_name = request.POST.get("machine_name")
            master.machine_unique_id = new_machine_unique_id
            master.installation_date = request.POST.get("installation_date")
            master.save()

            print("Updated master:", master.id)

            # ==================================================
            # 2️⃣ UPDATE DETAILS
            # ==================================================
            for d in master.details.all():
                d.value = request.POST.get(f"field_{d.id}")
                d.save()

            print("Updated detail fields")

            headers_json = {
                "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
                "Content-Type": "application/json",
            }

            headers_file = {
                "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
            }

            # ==================================================
            # 3️⃣ DELETE FILES
            # ==================================================
            delete_doc_ids = [i for i in request.POST.getlist("delete_docs[]") if i]
            print("DELETE DOC IDS:", delete_doc_ids)

            for doc_id in delete_doc_ids:

                doc = MachineDocument.objects.get(id=doc_id, master=master)
                file_id = doc.file_id

                print(
                    "REMOVING FILE:", file_id, "FROM COLLECTION:", master.collection_id
                )

                if master.collection_id:
                    remove_url = (
                        f"{settings.RPT_API_BASE_URL}"
                        f"/api/v1/knowledge/{master.collection_id}/file/remove"
                    )

                    remove_resp = requests.post(
                        remove_url,
                        headers=headers_json,
                        json={"file_id": file_id},
                    )

                    print("Remove status:", remove_resp.status_code)

                doc.delete()
                print("Deleted local MachineDocument")

            # ==================================================
            # 4️⃣ UPLOAD + WAIT + COLLECT ALL FILE IDS
            # ==================================================
            uploaded_files = []

            for doc_key, _ in doc_types:

                for file in request.FILES.getlist(doc_key):

                    print("\nUploading:", file.name)

                    upload_resp = requests.post(
                        f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                        headers=headers_file,
                        files={"file": (file.name, file.file, file.content_type)},
                    )
                    upload_resp.raise_for_status()

                    file_id = upload_resp.json()["id"]
                    print("Uploaded ID:", file_id)

                    MachineDocument.objects.create(
                        master=master,
                        doc_type=doc_key,
                        file=file,
                        file_id=file_id,
                    )

                    status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"

                    for _ in range(15):

                        status = requests.get(status_url, headers=headers_file).json()[
                            "data"
                        ]["status"]
                        print("Processing:", status)

                        if status in ["processed", "completed"]:
                            uploaded_files.append(file_id)
                            print("READY TO ATTACH:", file_id)
                            break

                        time.sleep(1)

            print("\nALL UPLOADED FILE IDS:", uploaded_files)

            # ==================================================
            # 5️⃣ ATTACH ALL FILES TO SAME COLLECTION
            # ==================================================
            if uploaded_files and master.collection_id:

                print("\nATTACHING TO COLLECTION:", master.collection_id)

                add_url = (
                    f"{settings.RPT_API_BASE_URL}"
                    f"/api/v1/knowledge/{master.collection_id}/file/add"
                )

                for fid in uploaded_files:

                    print("ATTACHING FILE:", fid)

                    resp = requests.post(
                        add_url,
                        headers=headers_json,
                        json={"file_id": fid},
                    )

                    print("Attach status:", resp.status_code)
                    print("Attach response:", resp.text)

                    # 🔴 If RPT says already exists / empty → skip
                    if resp.status_code == 400:
                        print("SKIPPING FILE (already exists / empty):", fid)
                        continue

                    resp.raise_for_status()

            # FINAL CONFIRM PRINT
            for fid in uploaded_files:
                print(
                    "FILE",
                    fid,
                    "SUCCESSFULLY ADDED TO COLLECTION",
                    master.collection_id,
                )

            print("\n================ MACHINE EDIT END ================\n")

            messages.success(request, "Machine updated successfully.")
            return redirect(request.path)

        except Exception:
            traceback.print_exc()
            CreateLog(
                request,
                "2",
                f"Machine edit failed | Machine:{master.machine_unique_id if 'master' in locals() else 'Unknown'} | Error:{traceback.format_exc()}",
            )
            messages.error(request, "Error while updating machine.")

    return render(
        request,
        "mbd_machine/edit_master.html",
        {
            "master": master,
            "doc_types": doc_types,
        },
    )


@login_required
def machine_delete(request, id):

    try:
        MachineMaster.objects.filter(id=id).delete()
        CreateLog(request, "1", f"Deleted machine master ID: {id}")
        return redirect("machine_master_list")
    except Exception as e:
        CreateLog(request, "2", f"Failed to delete machine master ID {id}: {str(e)}")
        raise


@login_required(login_url="signin")
def machine_field_master_view(request):

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
    if request.method == "POST":
        try:
            name = request.POST.get("field_name", "").strip().upper()

            if name:
                MachineFieldMaster.objects.create(
                    plant=employee.plant, name=name, is_active=True
                )
                CreateLog(request, "1", f"Created machine field master: {name}")
                messages.success(request, "Field Created Successfully")
                return redirect("machine_field_master")
        except Exception as e:
            CreateLog(request, "2", f"Failed to create machine field master: {str(e)}")
            raise

    # 🔹 List
    masters = MachineFieldMaster.objects.filter(**plant_filter).order_by("id")

    return render(request, "mbd_machine/add_field_master.html", {"masters": masters})


@login_required
def machine_field_edit(request, id):
    field = get_object_or_404(MachineFieldMaster, id=id)

    if request.method == "POST":
        try:
            new_name = request.POST.get("field_name", "").strip().upper()
            if new_name:
                field.name = new_name
                field.save()
                CreateLog(request, "1", f"Edited machine field master ID: {id}")
                return redirect("machine_field_master")
        except Exception as e:
            CreateLog(
                request, "2", f"Failed to edit machine field master ID {id}: {str(e)}"
            )
            raise

    return redirect("machine_field_master")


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


@login_required
def machine_field_delete(request, id):
    field = get_object_or_404(MachineFieldMaster, id=id)

    if request.method == "POST":
        try:
            field.delete()
            CreateLog(request, "1", f"Deleted machine field master ID: {id}")
        except Exception as e:
            CreateLog(
                request, "2", f"Failed to delete machine field master ID {id}: {str(e)}"
            )
            raise

    return redirect("machine_field_master")
