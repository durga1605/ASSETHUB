"""Django views for machine master management, including creation"""

from io import BytesIO
import time
import traceback
import qrcode
import requests
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.urls import reverse
from django.conf import settings
from django.db import transaction
from django.core.files import File

from django.shortcuts import render, redirect, get_object_or_404
from Core.utils.createLog import CreateLog
from Accounts.models import Employee, Plant, SapPlant
from ...models.extra import AssetLogs

from ...models.asset import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
    MachineServiceHistory,
)


def _fetch_sap_equipments(plant_filter):
    """Fetch SAP equipments for the given plant filter."""
    sap_equipments = []
    try:
        sap_plant = SapPlant.objects.filter(**plant_filter).first()
        if not sap_plant:
            return sap_equipments

        url = settings.SFQA_BAPI + "/api/v1/call_bapi"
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
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        data = response.json()

        pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])
        sap_equipments = sorted(
            {item.get("EQUIPMENT") for item in pm_breakdown if item.get("EQUIPMENT")}
        )
    except Exception:
        pass

    return sap_equipments


def _process_sap_service_history(request, master, machine_id, assigned_plant):
    """Process and create service history records from SAP."""
    try:
        sap_plant = SapPlant.objects.filter(plant=assigned_plant).first()
        if not sap_plant:
            CreateLog(
                request,
                "1",
                f"No SAP mapping for {assigned_plant.code} skipping service history",
            )
            return

        url = settings.SFQA_BAPI + "/api/v1/call_bapi"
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
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])

        for item in pm_breakdown:
            if item.get("EQUIPMENT") == machine_id:
                plant_code = item.get("WERKS")
                if plant_code:
                    plant_obj = Plant.objects.filter(code=plant_code).first()
                    if plant_obj:
                        MachineServiceHistory.objects.create(
                            machine=master,
                            plant=plant_obj,
                            notification=item.get("NOTIFICATION_NO"),
                            equipment=item.get("EQUIPMENT"),
                            equipment_description=item.get("EQUIPMENT_DESC"),
                            problem=item.get("NOTIFICATION_DESC"),
                            work_center=item.get("WORK_CENTER"),
                            start_date=item.get("START_DATE"),
                            start_time=item.get("START_TIME"),
                            end_date=item.get("END_DATE"),
                            end_time=item.get("END_TIME"),
                            downtime=item.get("DOWNTIME"),
                            status=item.get("SYSTEM_STATUS"),
                        )
    except Exception as e:
        AssetLogs.log(
            request,
            "2",
            f"SAP service failed for machine {machine_id} | Error: {str(e)}",
        )


def _upload_machine_files(request, master, assigned_plant, doc_types):
    """Upload machine documents and return list of successfully uploaded file IDs."""
    headers_file = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}
    uploaded_files = []

    for doc_key, _ in doc_types:
        files = request.FILES.getlist(doc_key)
        for file in files:
            try:
                content_type = file.content_type
                upload_resp = requests.post(
                    f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                    headers=headers_file,
                    files={"file": (file.name, file.file, content_type)},
                    timeout=10,
                )
                upload_resp.raise_for_status()
                upload_data = upload_resp.json()
                file_id = upload_data.get("id")

                CreateLog(
                    request,
                    "1",
                    f"File uploaded successfully: {file.name} -> ID: {file_id}",
                )

                MachineDocument.objects.create(
                    plant=assigned_plant,
                    master=master,
                    doc_type=doc_key,
                    file=file,
                    file_id=file_id,
                )

                # Wait for file processing
                if _wait_file_processing(request, file, file_id, headers_file):
                    uploaded_files.append(file_id)

            except requests.exceptions.RequestException as e:
                if hasattr(e, "response") and e.response is not None:
                    CreateLog(
                        request,
                        "2",
                        f"RPT error uploading {file.name}: {e.response.text}",
                    )
                CreateLog(
                    request,
                    "2",
                    f"RPT server error uploading {file.name}: {str(e)}",
                )

    return uploaded_files


def _wait_file_processing(request, file, file_id, headers_file):
    """Wait for a file to be processed and return True if successful."""
    status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
    start_time = time.time()
    timeout_seconds = 10
    retry_delay = 0.5

    while True:
        try:
            status_resp = requests.get(status_url, headers=headers_file, timeout=10)
            status_resp.raise_for_status()
            status_data = status_resp.json()
            status = status_data.get("data", {}).get("status", "")

            if status in ["processed", "completed"]:
                return True

        except requests.RequestException:
            pass

        if time.time() - start_time > timeout_seconds:
            CreateLog(request, "2", f"File processing timeout for {file.name}")
            return False

        time.sleep(retry_delay)

    return False


def _create_knowledge_collection(request, machine_name, master):
    """Create a knowledge collection for the machine and return collection ID."""
    headers_json = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    create_collection_url = f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/create"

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

    collection_id = None
    try:
        resp.raise_for_status()
        collection_response = resp.json()
        CreateLog(
            request,
            "1",
            f"Collection response JSON: {collection_response}",
        )
        collection_id = collection_response.get("id")
    except requests.exceptions.RequestException as e:
        AssetLogs.log(
            request,
            "2",
            f"Collection creation failed | Error: {str(e)}",
        )
    except Exception:
        CreateLog(
            request,
            "2",
            f"Error parsing collection response: {traceback.format_exc()}",
        )

    if collection_id:
        CreateLog(
            request,
            "1",
            f"Created collection {collection_id} for machine {machine_name}",
        )

    return collection_id


def _attach_files_to_collection(request, collection_id, uploaded_files):
    """Attach all uploaded files to the knowledge collection."""
    if not collection_id or not uploaded_files:
        return

    add_file_url = (
        f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/{collection_id}/file/add"
    )

    headers_add = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    for file_id in uploaded_files:
        CreateLog(
            request,
            "1",
            f"Attempting to attach file {file_id} to collection {collection_id}",
        )

        add_resp = requests.post(
            add_file_url,
            headers=headers_add,
            json={"file_id": file_id},
            timeout=10,
        )

        CreateLog(request, "1", f"Attach response status: {add_resp.status_code}")
        CreateLog(request, "1", f"Attach response text: {add_resp.text}")

        if (
            add_resp.status_code == 400
            and "content provided is empty" in add_resp.text.lower()
        ):
            CreateLog(request, "1", f"Skipping attach for {file_id} (empty)")
        else:
            try:
                add_resp.raise_for_status()
                CreateLog(
                    request,
                    "1",
                    f"Attached file {file_id} to collection {collection_id}",
                )
            except requests.exceptions.RequestException as e:
                CreateLog(request, "2", f"Attach raise_for_status error: {e}")


# ========== HELPER FUNCTIONS FOR machine_edit ==========


def _delete_edit_documents(request, master, delete_doc_ids):
    """Delete documents from machine and knowledge collection."""
    headers_json = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    for doc_id in delete_doc_ids:
        try:
            doc = MachineDocument.objects.get(id=doc_id, master=master)
            file_id = doc.file_id

            if master.collection_id:
                remove_url = (
                    f"{settings.RPT_API_BASE_URL}"
                    f"/api/v1/knowledge/{master.collection_id}/file/remove"
                )

                remove_resp = requests.post(
                    remove_url,
                    headers=headers_json,
                    json={"file_id": file_id},
                    timeout=10,
                )

                print("Remove status:", remove_resp.status_code)

            doc.delete()
            print("Deleted local MachineDocument")
        except MachineDocument.DoesNotExist:
            pass


def _upload_edit_files(request, master, doc_types):
    """Upload files in edit mode and return list of processed file IDs."""
    headers_file = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
    }
    uploaded_files = []

    for doc_key, _ in doc_types:
        for file in request.FILES.getlist(doc_key):
            print("\nUploading:", file.name)

            try:
                upload_resp = requests.post(
                    f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                    headers=headers_file,
                    files={"file": (file.name, file.file, file.content_type)},
                    timeout=10,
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

                if _wait_edit_file_processing(file, file_id, headers_file):
                    uploaded_files.append(file_id)

            except requests.exceptions.RequestException as e:
                print(f"Error uploading {file.name}: {str(e)}")

    return uploaded_files


def _wait_edit_file_processing(file, file_id, headers_file):
    """Wait for file processing in edit mode and return True if successful."""
    status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
    start_time = time.time()
    timeout_seconds = 15
    retry_delay = 0.5

    while True:
        try:
            resp = requests.get(status_url, headers=headers_file, timeout=10)
            resp.raise_for_status()

            status = resp.json().get("data", {}).get("status", "")
            print("Processing:", status)

            if status in ["processed", "completed"]:
                print("READY TO ATTACH:", file_id)
                return True

        except requests.RequestException:
            pass

        if time.time() - start_time > timeout_seconds:
            print(f"Timeout while processing file {file_id}")
            return False

        time.sleep(retry_delay)

    return False


def _attach_edit_files(master, uploaded_files):
    """Attach files to collection in edit mode."""
    if not uploaded_files or not master.collection_id:
        return

    headers_json = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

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
            timeout=10,
        )

        print("Attach status:", resp.status_code)
        print("Attach response:", resp.text)

        if resp.status_code == 400:
            print("SKIPPING FILE (already exists / empty):", fid)
            continue

        try:
            resp.raise_for_status()
            print("FILE", fid, "SUCCESSFULLY ADDED TO COLLECTION", master.collection_id)
        except requests.exceptions.RequestException as e:
            print(f"Error attaching file {fid}: {str(e)}")


@login_required(login_url="signin")
def create_machine_master(request):
    """Create a new MachineMaster record with details, documents, and knowledge collection."""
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
            if sap_plant:

                url = settings.SFQA_BAPI + "/api/v1/call_bapi"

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
            CreateLog(
                request,
                "2",
                f"SAP equipment fetch error: {traceback.format_exc()}",
            )
        if request.method == "POST":

            try:

                with transaction.atomic():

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
                        return redirect(reverse("create_machine_master"))

                    if not machine_select and not machine_manual:
                        messages.error(request, "Equipment is required.")
                        return redirect(reverse("create_machine_master"))

                    machine_id = machine_select if machine_select else machine_manual
                    machine_id = machine_id.strip().upper()

                    assigned_plant_code = request.POST.get("assigned_plant")
                    assigned_plant = None
                    if assigned_plant_code:
                        try:
                            assigned_plant = Plant.objects.get(code=assigned_plant_code)
                        except Plant.DoesNotExist:
                            messages.error(request, "Selected plant is invalid.")
                            return redirect(reverse("create_machine_master"))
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
                            CreateLog(
                                request,
                                "1",
                                "No SAP mapping for"
                                f"{assigned_plant.code} skipping service history",
                            )
                        else:
                            url = settings.SFQA_BAPI + "/api/v1/call_bapi"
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
                                            pass
                    except Exception as e:
                        AssetLogs.log(
                            request,
                            "2",
                            f"SAP service failed for machine {machine_id} | Error: {str(e)}",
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

                                CreateLog(
                                    request,
                                    "1",
                                    f"File uploaded successfully: {file.name} -> ID: {file_id}",
                                )

                                MachineDocument.objects.create(
                                    plant=assigned_plant,
                                    master=master,
                                    doc_type=doc_key,
                                    file=file,
                                    file_id=file_id,
                                )

                                status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"

                                start_time = time.time()
                                timeout_seconds = 10  # total wait time
                                retry_delay = 0.5  # retry interval

                                while True:
                                    try:
                                        status_resp = requests.get(
                                            status_url, headers=headers_file, timeout=10
                                        )
                                        status_resp.raise_for_status()

                                        status_data = status_resp.json()
                                        status = status_data.get("data", {}).get(
                                            "status", ""
                                        )

                                        if status in ["processed", "completed"]:
                                            uploaded_files.append(file_id)
                                            break

                                    except requests.RequestException:
                                        # optional: ignore and retry
                                        pass

                                    # ⛔ timeout condition (replaces for-else logic)
                                    if time.time() - start_time > timeout_seconds:
                                        CreateLog(
                                            request,
                                            "2",
                                            f"File processing timeout for {file.name}",
                                        )
                                        break

                                    time.sleep(retry_delay)

                            except requests.exceptions.RequestException as e:
                                if hasattr(e, "response") and e.response is not None:

                                    CreateLog(
                                        request,
                                        "2",
                                        f"RPT error uploading {file.name}: {e.response.text}",
                                    )

                                CreateLog(
                                    request,
                                    "2",
                                    f"RPT server error uploading {file.name}: {str(e)}",
                                )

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
                            f"Collection creation failed for machine"
                            f"{machine_id} "
                            f"| Error: {str(e)}",
                        )

                    CreateLog(
                        request,
                        "1",
                        f"Collection creation response: {resp.status_code} - {resp.text}",
                    )

                    try:
                        collection_response = resp.json()
                        CreateLog(
                            request,
                            "1",
                            f"Collection response JSON: {collection_response}",
                        )
                        collection_id = collection_response.get("id")
                    except Exception:
                        CreateLog(
                            request,
                            "2",
                            f"Error parsing collection response: {traceback.format_exc()}",
                        )

                    CreateLog(
                        request,
                        "1",
                        f"Created collection {collection_id} for machine {master.machine_name}",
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
                        CreateLog(
                            request,
                            "1",
                            f"Attempting to attach file {file_id} to collection {collection_id}",
                        )
                        CreateLog(request, "1", f"Add file URL: {add_file_url}")

                        add_resp = requests.post(
                            add_file_url,
                            headers=headers_add,
                            json={"file_id": file_id},
                            timeout=10,
                        )

                        CreateLog(
                            request,
                            "1",
                            f"Attach response status: {add_resp.status_code}",
                        )
                        CreateLog(
                            request, "1", f"Attach response text: {add_resp.text}"
                        )

                        if (
                            add_resp.status_code == 400
                            and "content provided is empty" in add_resp.text.lower()
                        ):
                            CreateLog(
                                request, "1", f"Skipping attach for {file_id} (empty)"
                            )
                        else:
                            try:
                                add_resp.raise_for_status()
                            except requests.exceptions.RequestException as e:
                                CreateLog(
                                    request, "2", f"Attach raise_for_status error: {e}"
                                )

                            CreateLog(
                                request,
                                "1",
                                f"Attached file"
                                f"{file_id}"
                                f"to collection {collection_id}",
                            )

                    messages.success(request, "Machine Master created successfully.")

                    return redirect("machine_master_list")

            except Exception:

                AssetLogs.log(
                    request,
                    "2",
                    f"Machine master creation failed" f"Error:{traceback.format_exc()}",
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

    AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
    logout(request)
    return redirect("signin")


@login_required
def machine_edit(request, machine_id):
    """Edit machine master details, documents, and knowledge collection."""
    master = MachineMaster.objects.get(id=machine_id)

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
                        timeout=10,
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
                        timeout=10,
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

                    start_time = time.time()
                    timeout_seconds = 15  # total max wait
                    retry_delay = 0.5  # retry interval

                    while True:
                        try:
                            resp = requests.get(
                                status_url, headers=headers_file, timeout=10
                            )
                            resp.raise_for_status()

                            status = resp.json().get("data", {}).get("status", "")
                            print("Processing:", status)

                            if status in ["processed", "completed"]:
                                uploaded_files.append(file_id)
                                print("READY TO ATTACH:", file_id)
                                break

                        except requests.RequestException:
                            # ignore and retry
                            pass

                        # ⛔ timeout condition
                        if time.time() - start_time > timeout_seconds:
                            print(f"Timeout while processing file {file_id}")
                            break

                        time.sleep(retry_delay)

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
                        timeout=10,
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
            return redirect(reverse("machine_edit"))

        except Exception:
            traceback.print_exc()
            CreateLog(
                request,
                "2",
                f"Machine edit failed  Error:{traceback.format_exc()}",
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
def machine_delete(request, machine_id):
    """Delete a machine master and its associated data."""
    try:
        MachineMaster.objects.filter(id=machine_id).delete()
        CreateLog(request, "1", f"Deleted machine master ID: {machine_id}")
        return redirect("machine_master_list")
    except Exception as e:
        CreateLog(
            request, "2", f"Failed to delete machine master ID {machine_id}: {str(e)}"
        )
        raise


@login_required(login_url="signin")
def machine_field_master_view(request):
    """View to manage machine field master entries (add/edit/delete)."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    plant_filter = ""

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
def machine_field_edit(request, machine_id):
    """Edit a machine field master entry."""
    field = get_object_or_404(MachineFieldMaster, id=machine_id)

    if request.method == "POST":
        try:
            new_name = request.POST.get("field_name", "").strip().upper()
            if new_name:
                field.name = new_name
                field.save()
                CreateLog(request, "1", f"Edited machine field master ID: {machine_id}")
                return redirect("machine_field_master")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to edit machine field master ID {machine_id}: {str(e)}",
            )
            raise

    return redirect("machine_field_master")


@login_required
def machine_field_delete(request, machine_id):
    """Delete a machine field master entry."""
    field = get_object_or_404(MachineFieldMaster, id=machine_id)

    if request.method == "POST":
        try:
            field.delete()
            CreateLog(request, "1", f"Deleted machine field master ID: {machine_id}")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to delete machine field master ID {machine_id}: {str(e)}",
            )
            raise

    return redirect("machine_field_master")
