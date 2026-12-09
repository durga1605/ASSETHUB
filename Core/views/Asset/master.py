"""Django views for machine master"""

import time
import traceback
from io import BytesIO

import qrcode
import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.files import File
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from Accounts.models import Employee, Plant, SapPlant
from Core.utils.createLog import CreateLog

from ...models.asset import (
    MachineDocument,
    MachineFieldMaster,
    MachineMaster,
    MachineMasterDetail,
    MachineServiceHistory,
    MachineTypeMaster,
)
from ...models.extra import AssetLogs

RPT_USER_ERROR_MSG = (
    "RPT server is having a problem. Could not upload documents. "
    "Machine details were not saved."
)
RPT_COLLECTION_TIMEOUT = (3, 6)
RPT_FILE_UPLOAD_TIMEOUT = 8
RPT_FILE_STATUS_MAX_WAIT = 5
RPT_ATTACH_TIMEOUT = 10


def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _machine_master_response(
    request, ok, message, redirect_url=None, status=200, render_context=None
):
    if _is_ajax(request):
        payload = {"ok": ok, "message": message}
        if redirect_url:
            payload["redirect_url"] = redirect_url
        if not ok:
            request.session["machine_master_error"] = message
            payload["reload_url"] = reverse("create_machine_master")
        return JsonResponse(payload, status=status)
    if ok:
        messages.success(request, message)
        return redirect(redirect_url or "machine_master_list")
    messages.error(request, message)
    return render(
        request,
        "mbd_machine/machine_master.html",
        render_context or {},
    )


def _create_rpt_knowledge_collection(request, machine_name, machine_unique_id):
    headers_json = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }
    create_collection_url = f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/create"
    payload = {
        "name": f"Machine-{machine_unique_id}",
        "description": f"Knowledge base for machine {machine_name}",
    }
    create_error = None
    for attempt in range(1, 3):
        try:
            resp = requests.post(
                create_collection_url,
                headers=headers_json,
                json=payload,
                timeout=RPT_COLLECTION_TIMEOUT,
            )
            CreateLog(
                request,
                "1",
                f"Collection create attempt {attempt}: "
                f"{resp.status_code} - {resp.text}",
            )
            resp.raise_for_status()
            collection_response = resp.json()
            collection_id = collection_response.get("id")
            if collection_id:
                return collection_id
            create_error = RuntimeError(
                "Collection API success but missing collection id"
            )
        except Exception as exc:
            create_error = exc
            AssetLogs.log(
                request,
                "2",
                f"Collection creation attempt {attempt} failed for "
                f"machine {machine_unique_id} | Error: {exc}",
            )
            if attempt < 2:
                time.sleep(10)  # nosemgrep
    raise RuntimeError(
        f"Collection creation failed in RPT service: {create_error}"
    ) from create_error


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
        machine_types = MachineTypeMaster.objects.filter(**plant_filter, is_active=True)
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

        flash_error = request.session.pop("machine_master_error", None)

        def _form_context(**extra):
            ctx = {
                "fields": fields,
                "doc_types": doc_types,
                "sap_equipments": sap_equipments,
                "plant_options": plant_options,
                "selected_plant_code": selected_plant_code,
                "machine_types": machine_types,
            }

            if flash_error and "error_message" not in extra:
                ctx["error_message"] = flash_error

            ctx.update(extra)
            return ctx

        if request.method == "POST":

            try:
                assigned_plant = None

                machine_name = request.POST.get("machine_name", "").strip().upper()

                machine_select = request.POST.get("machine_unique_id")
                machine_manual = request.POST.get("machine_manual")

                if machine_select and machine_manual:
                    return _machine_master_response(
                        request,
                        False,
                        "Select equipment OR enter manually, not both.",
                        status=400,
                        render_context=_form_context(),
                    )

                if not machine_select and not machine_manual:
                    return _machine_master_response(
                        request,
                        False,
                        "Equipment is required.",
                        status=400,
                        render_context=_form_context(),
                    )

                machine_id = machine_select if machine_select else machine_manual

                machine_id = machine_id.strip().upper()

                assigned_plant_code = request.POST.get("assigned_plant")
                assigned_plant = None

                if assigned_plant_code:
                    try:
                        assigned_plant = Plant.objects.get(code=assigned_plant_code)
                    except Plant.DoesNotExist:
                        return _machine_master_response(
                            request,
                            False,
                            "Selected plant is invalid.",
                            status=400,
                            render_context=_form_context(),
                        )
                else:
                    assigned_plant = employee.plant

                duplicate_filter = {"plant": assigned_plant}

                if MachineMaster.objects.filter(
                    **duplicate_filter, machine_unique_id=machine_id
                ).exists():

                    return _machine_master_response(
                        request,
                        False,
                        "Machine with this unique ID already exists.",
                        status=400,
                        render_context=_form_context(duplicate_error=True),
                    )

                try:
                    collection_id = _create_rpt_knowledge_collection(
                        request, machine_name, machine_id
                    )

                except Exception as exc:

                    AssetLogs.log(
                        request,
                        "2",
                        f"RPT collection pre-check failed for " f"{machine_id}: {exc}",
                    )

                    return _machine_master_response(
                        request,
                        False,
                        RPT_USER_ERROR_MSG,
                        status=503,
                        render_context=_form_context(),
                    )

                installation_date = request.POST.get("installation_date")
                machine_type_id = request.POST.get("machine_type") or None

                keys = request.POST.getlist("key[]")
                values = request.POST.getlist("value[]")

                with transaction.atomic():

                    master = MachineMaster.objects.create(
                        plant=assigned_plant,
                        machine_name=machine_name,
                        machine_unique_id=machine_id,
                        installation_date=installation_date,
                        collection_id=collection_id,
                        machine_type_id=machine_type_id,
                    )

                    qr_data = f"MACHINE:{master.machine_unique_id}"

                    qr = qrcode.make(qr_data)

                    buffer = BytesIO()
                    qr.save(buffer, format="PNG")

                    file_name = f"machine_{master.machine_unique_id}.png"

                    master.qr_code.save(file_name, File(buffer), save=True)

                    # =====================================================
                    # SAP SERVICE HISTORY
                    # =====================================================

                    try:
                        sap_plant = SapPlant.objects.filter(
                            plant=assigned_plant
                        ).first()

                        if not sap_plant:

                            CreateLog(
                                request,
                                "1",
                                "No SAP mapping for"
                                f"{assigned_plant.code} "
                                "skipping service history",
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

                    except Exception as e:

                        AssetLogs.log(
                            request,
                            "2",
                            f"SAP service failed for machine "
                            f"{machine_id} | Error: {str(e)}",
                        )

                    # =====================================================
                    # MACHINE MASTER DETAILS
                    # =====================================================

                    for k, v in zip(keys, values):

                        if k and v:

                            MachineMasterDetail.objects.create(
                                plant=assigned_plant, master=master, key=k, value=v
                            )

                    # =====================================================
                    # 2️⃣ UPLOAD FILES TO RPT
                    # =====================================================

                    headers_file = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}

                    uploaded_files = []

                    MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB

                    for doc_key, _ in doc_types:

                        files = request.FILES.getlist(doc_key)

                        for file in files:

                            try:
                                print("\n" + "=" * 70)
                                print("FILE RECEIVED :", file.name)
                                print("FILE TYPE     :", file.content_type)
                                print(
                                    "FILE SIZE     :",
                                    f"{file.size / (1024 * 1024):.2f} MB",
                                )
                                print("=" * 70)

                                # =====================================================
                                # ONLY PDF ALLOWED
                                # =====================================================

                                if file.content_type != "application/pdf":

                                    print("❌ SKIPPED")
                                    print("REASON : NOT A PDF")
                                    print("DB     : NOT SAVED")
                                    print("RPT    : NOT UPLOADED")

                                    CreateLog(
                                        request,
                                        "2",
                                        f"Skipping file {file.name}: "
                                        f"Only PDF files are allowed.",
                                    )

                                    continue

                                # =====================================================
                                # FILE > 25 MB
                                # SAVE TO DB ONLY - NO RPT
                                # =====================================================

                                if file.size > MAX_FILE_SIZE:

                                    print("⚠️ FILE GREATER THAN 25 MB")
                                    print("DB     : SAVING")
                                    print("RPT    : NOT UPLOADING")
                                    print("FILE ID: NULL")

                                    CreateLog(
                                        request,
                                        "2",
                                        f"File {file.name} is "
                                        f"{file.size / (1024 * 1024):.2f} MB. "
                                        f"Saving to DB without RPT upload.",
                                    )

                                    MachineDocument.objects.create(
                                        plant=assigned_plant,
                                        master=master,
                                        doc_type=doc_key,
                                        file=file,
                                        file_id=None,
                                    )

                                    print("✅ SAVED TO DB")
                                    print("RPT UPLOAD : SKIPPED")

                                    continue

                                # =====================================================
                                # PDF <= 25 MB
                                # UPLOAD TO RPT
                                # =====================================================

                                print("✅ VALID PDF <= 25 MB")
                                print("RPT    : UPLOADING...")
                                print("DB     : WILL SAVE AFTER RPT UPLOAD")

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
                                    timeout=RPT_FILE_UPLOAD_TIMEOUT,
                                )

                                upload_resp.raise_for_status()

                                upload_data = upload_resp.json()

                                file_id = upload_data.get("id")

                                print("✅ RPT UPLOAD SUCCESS")
                                print("FILE NAME :", file.name)
                                print("RPT ID    :", file_id)

                                # =====================================================
                                # SAVE TO DB
                                # =====================================================

                                MachineDocument.objects.create(
                                    plant=assigned_plant,
                                    master=master,
                                    doc_type=doc_key,
                                    file=file,
                                    file_id=file_id,
                                )

                                print("✅ SAVED TO DB")
                                print("FILE NAME :", file.name)
                                print("RPT ID    :", file_id)

                                # =====================================================
                                # WAIT FOR RPT PROCESSING
                                # =====================================================

                                status_url = (
                                    f"{settings.RPT_API_BASE_URL}"
                                    f"/api/v1/files/{file_id}"
                                )

                                start_time = time.time()
                                timeout_seconds = RPT_FILE_STATUS_MAX_WAIT

                                while True:

                                    try:

                                        status_resp = requests.get(
                                            status_url,
                                            headers=headers_file,
                                            timeout=10,
                                        )

                                        status_resp.raise_for_status()

                                        status_data = status_resp.json()

                                        status = status_data.get("data", {}).get(
                                            "status", ""
                                        )

                                        if status in ["processed", "completed"]:

                                            uploaded_files.append(file_id)

                                            print("✅ RPT PROCESSING COMPLETED")
                                            print("RPT ID :", file_id)

                                            break

                                    except requests.RequestException:
                                        pass

                                    if time.time() - start_time > timeout_seconds:

                                        print("⚠️ RPT PROCESSING TIMEOUT")
                                        print("FILE :", file.name)
                                        print("RPT ID :", file_id)

                                        CreateLog(
                                            request,
                                            "2",
                                            f"File processing timeout "
                                            f"for {file.name}",
                                        )

                                        break

                                    time.sleep(10)

                            except requests.exceptions.RequestException as e:

                                print("❌ RPT ERROR")
                                print("FILE :", file.name)
                                print("ERROR:", str(e))

                                if hasattr(e, "response") and e.response is not None:

                                    CreateLog(
                                        request,
                                        "2",
                                        f"RPT error uploading "
                                        f"{file.name}: "
                                        f"{e.response.text}",
                                    )

                                CreateLog(
                                    request,
                                    "2",
                                    f"RPT server error uploading "
                                    f"{file.name}: {str(e)}",
                                )
                    # =====================================================
                    # 3️⃣ ATTACH FILES TO COLLECTION
                    # =====================================================

                    attach_failed_files = []

                    if uploaded_files and collection_id:

                        add_file_url = (
                            f"{settings.RPT_API_BASE_URL}"
                            f"/api/v1/knowledge/"
                            f"{collection_id}/file/add"
                        )

                        headers_add = {
                            "Authorization": (f"Bearer {settings.RPT_API_TOKEN}"),
                            "Content-Type": "application/json",
                        }

                        for file_id in uploaded_files:

                            CreateLog(
                                request,
                                "1",
                                f"Attempting to attach file "
                                f"{file_id}"
                                f"to collection "
                                f"{collection_id}",
                            )

                            CreateLog(request, "1", f"Add file URL: {add_file_url}")

                            attach_ok = False
                            attach_error = None

                            for attempt in range(1, 3):

                                try:

                                    add_resp = requests.post(
                                        add_file_url,
                                        headers=headers_add,
                                        json={"file_id": file_id},
                                        timeout=RPT_ATTACH_TIMEOUT,
                                    )

                                    CreateLog(
                                        request,
                                        "1",
                                        f"Attach attempt {attempt} "
                                        f"status: "
                                        f"{add_resp.status_code}",
                                    )

                                    CreateLog(
                                        request,
                                        "1",
                                        f"Attach attempt {attempt} "
                                        f"text: {add_resp.text}",
                                    )

                                    if (
                                        add_resp.status_code == 400
                                        and "content provided is empty"
                                        in add_resp.text.lower()
                                    ):

                                        CreateLog(
                                            request,
                                            "1",
                                            f"Skipping attach for "
                                            f"{file_id} (empty)",
                                        )

                                        attach_ok = True
                                        break

                                    add_resp.raise_for_status()

                                    CreateLog(
                                        request,
                                        "1",
                                        f"Attached file"
                                        f"{file_id}"
                                        f"to collection "
                                        f"{collection_id}",
                                    )

                                    attach_ok = True
                                    break

                                except Exception as e:

                                    attach_error = e

                                    CreateLog(
                                        request,
                                        "2",
                                        f"Attach attempt "
                                        f"{attempt} failed for "
                                        f"file {file_id}: {e}",
                                    )

                                    if attempt < 2:
                                        time.sleep(attempt)

                            if not attach_ok:

                                attach_failed_files.append(file_id)

                                CreateLog(
                                    request,
                                    "2",
                                    f"Unable to attach file "
                                    f"{file_id} to collection"
                                    f"{collection_id}: "
                                    f"{attach_error}",
                                )

                success_message = "Machine Master created successfully."

                if attach_failed_files:

                    success_message += (
                        " Some files were not attached to "
                        "the knowledge base; "
                        "you can retry from Edit Machine."
                    )

                list_url = reverse("machine_master_list")

                return _machine_master_response(
                    request,
                    True,
                    success_message,
                    redirect_url=list_url,
                )

            except Exception as e:

                AssetLogs.log(
                    request,
                    "2",
                    "Machine master creation failed " f"Error:{traceback.format_exc()}",
                )

                error_message = f"Machine creation failed: {e}"

                if "RPT" in str(e) or "Collection" in str(e):
                    error_message = RPT_USER_ERROR_MSG

                return _machine_master_response(
                    request,
                    False,
                    error_message,
                    status=500,
                    render_context=_form_context(
                        selected_plant_code=(
                            assigned_plant.code
                            if assigned_plant
                            else selected_plant_code
                        ),
                    ),
                )

        return render(
            request,
            "mbd_machine/machine_master.html",
            _form_context(),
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
                    "machine_types": MachineTypeMaster.objects.filter(is_active=True),
                }

                return render(request, "mbd_machine/edit_master.html", context)

            master.machine_name = request.POST.get("machine_name")

            master.machine_type_id = request.POST.get("machine_type") or None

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
                "Authorization": (f"Bearer {settings.RPT_API_TOKEN}"),
                "Content-Type": "application/json",
            }

            headers_file = {
                "Authorization": (f"Bearer {settings.RPT_API_TOKEN}"),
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
                        f"/api/v1/knowledge/"
                        f"{master.collection_id}/file/remove"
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

            MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB

            for doc_key, _ in doc_types:

                for file in request.FILES.getlist(doc_key):

                    print("\nUploading:", file.name)
                    # ==================================================
                    # ONLY PDF ALLOWED
                    # ==================================================

                    if file.content_type != "application/pdf":

                        CreateLog(
                            request,
                            "2",
                            f"Skipping file {file.name}: "
                            f"Only PDF files are allowed.",
                        )

                        continue

                    # ==================================================
                    # FILE GREATER THAN 25 MB
                    # SAVE TO DB WITHOUT RPT
                    # ==================================================

                    if file.size > MAX_FILE_SIZE:

                        CreateLog(
                            request,
                            "2",
                            f"File {file.name} is "
                            f"{file.size / (1024 * 1024):.2f} MB. "
                            f"Saving to DB without RPT upload.",
                        )

                        MachineDocument.objects.create(
                            master=master,
                            doc_type=doc_key,
                            file=file,
                            file_id=None,
                        )

                        continue

                    # ==================================================
                    # UPLOAD TO RPT
                    # ==================================================

                    upload_resp = requests.post(
                        f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                        headers=headers_file,
                        files={"file": (file.name, file.file, file.content_type)},
                        timeout=10,
                    )

                    upload_resp.raise_for_status()

                    file_id = upload_resp.json()["id"]

                    print("Uploaded ID:", file_id)

                    # ==================================================
                    # SAVE TO DB
                    # ==================================================

                    MachineDocument.objects.create(
                        master=master,
                        doc_type=doc_key,
                        file=file,
                        file_id=file_id,
                    )

                    # ==================================================
                    # WAIT FOR RPT PROCESSING
                    # ==================================================

                    status_url = (
                        f"{settings.RPT_API_BASE_URL}" f"/api/v1/files/{file_id}"
                    )

                    start_time = time.time()

                    timeout_seconds = 15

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

                        if time.time() - start_time > timeout_seconds:

                            print("Timeout while processing " f"file {file_id}")

                            break

                        time.sleep(10)  # nosemgrep

            # ==================================================
            # 5️⃣ ATTACH ALL FILES TO SAME COLLECTION
            # ==================================================

            if uploaded_files and master.collection_id:

                print("\nATTACHING TO COLLECTION:", master.collection_id)

                add_url = (
                    f"{settings.RPT_API_BASE_URL}"
                    f"/api/v1/knowledge/"
                    f"{master.collection_id}/file/add"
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

                    # If RPT says already exists / empty → skip
                    if resp.status_code == 400:

                        print("SKIPPING FILE " "(already exists / empty):", fid)

                        continue

                    resp.raise_for_status()

            # ==================================================
            # FINAL CONFIRM PRINT
            # ==================================================

            for fid in uploaded_files:

                print(
                    "FILE",
                    fid,
                    "SUCCESSFULLY ADDED TO COLLECTION",
                    master.collection_id,
                )

            print("\n================ MACHINE EDIT END ================\n")

            messages.success(request, "Machine updated successfully.")

            return redirect(reverse("machine_edit", args=[master.id]))

        except Exception:

            traceback.print_exc()

            CreateLog(
                request,
                "2",
                "Machine edit failed  " f"Error:{traceback.format_exc()}",
            )

            messages.error(request, "Error while updating machine.")

    return render(
        request,
        "mbd_machine/edit_master.html",
        {
            "master": master,
            "doc_types": doc_types,
            "machine_types": MachineTypeMaster.objects.filter(is_active=True),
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
