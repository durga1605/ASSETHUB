from django.shortcuts import render, redirect, get_object_or_404
from ..models import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
    AssetLogs,
)
from Accounts.models import Employee, Plant
import qrcode
import requests
import time
import traceback
from django.core.files.base import ContentFile
from django.contrib.auth.decorators import login_required
from io import BytesIO
from django.http import HttpResponse
from django.contrib.auth import logout
from django.contrib import messages
from django.urls import reverse
from django.conf import settings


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

        if request.method == "POST":
            try:
                # =====================================================
                # 1️⃣ CREATE MACHINE MASTER (LOCAL DB)
                # =====================================================
                machine_name = request.POST.get("machine_name", "").strip().upper()
                machine_id = request.POST.get("machine_unique_id", "").strip().upper()
                installation_date = request.POST.get("installation_date")

                keys = request.POST.getlist("key[]")
                values = request.POST.getlist("value[]")

                master = MachineMaster.objects.create(
                    plant=employee.plant,
                    machine_name=machine_name,
                    machine_unique_id=machine_id,
                    installation_date=installation_date,
                )

                for k, v in zip(keys, values):
                    if k and v:
                        MachineMasterDetail.objects.create(
                            plant=employee.plant, master=master, key=k, value=v
                        )

                # =====================================================
                # 2️⃣ UPLOAD FILES FIRST (NO COLLECTION YET)
                # =====================================================
                headers_file = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}

                uploaded_files = []  # store file_id list

                for doc_key, _ in doc_types:
                    files = request.FILES.getlist(doc_key)

                    for file in files:
                        upload_resp = requests.post(
                            f"{settings.RPT_API_BASE_URL}/api/v1/files/",
                            headers=headers_file,
                            files={
                                "file": (
                                    file.name,
                                    file.file,
                                    file.content_type,
                                )
                            },
                        )
                        upload_resp.raise_for_status()

                        file_id = upload_resp.json().get("id")
                        uploaded_files.append(file_id)
                        print(f"Uploaded file {file.name} with ID {file_id}")
                        # Save locally
                        MachineDocument.objects.create(
                            plant=employee.plant,
                            master=master,
                            doc_type=doc_key,
                            file=file,
                            file_id=file_id,
                        )

                        # Check processing status
                        status_url = (
                            f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
                        )
                        for _ in range(5):
                            status_resp = requests.get(status_url, headers=headers_file)
                            status_resp.raise_for_status()
                            if status_resp.json()["data"]["status"] == "processed":
                                break
                            time.sleep(1)

                # =====================================================
                # 3️⃣ CREATE KNOWLEDGE COLLECTION (AFTER UPLOAD)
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
                )
                resp.raise_for_status()

                collection_id = resp.json().get("id")
                print(
                    f"Created collection {collection_id} for machine {master.machine_name}"
                )

                MachineMaster.objects.filter(**plant_filter, id=master.id).update(
                    collection_id=collection_id
                )

                # =====================================================
                # 4️⃣ ATTACH ALL FILES TO COLLECTION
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
                    add_resp = requests.post(
                        add_file_url,
                        headers=headers_add,
                        json={"file_id": file_id},
                    )

                    if (
                        add_resp.status_code == 400
                        and "content provided is empty" in add_resp.text.lower()
                    ):
                        print(f"Skipping attach for {file_id} (empty)")
                    else:
                        add_resp.raise_for_status()
                        print(f"Attached file {file_id} to collection {collection_id}")
                messages.success(request, "Machine Master created successfully.")
                return redirect("qr_view", pk=master.id)

            except Exception:
                messages.error(request, "Error while creating machine master.")
                traceback.print_exc()

        return render(
            request,
            "mbd_machine/machine_master.html",
            {
                "fields": fields,
                "doc_types": doc_types,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


def qr_view(request, pk):
    master = get_object_or_404(MachineMaster, pk=pk)

    # 🔑 Get UIN from details
    uin_obj = (
        master.details.filter(key__icontains="uin")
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
    if request.method == "POST":
        machine_qr = request.POST.get("machineQR", "").strip()

        detail = (
            MachineMasterDetail.objects.select_related("master")
            .filter(plant=employee.plant, key__icontains="uin", value=machine_qr)
            .first()
        )

        if not detail:
            return render(
                request,
                "mbd_machine/machine_pdf_operator.html",
                {"error": "Invalid Machine QR / UIN"},
            )

        return redirect(reverse("machine_web_view", args=[detail.master.id]))

    return render(request, "mbd_machine/machine_operator_qr.html")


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
            master.machine_name = request.POST.get("machine_name")
            master.machine_unique_id = request.POST.get("machine_unique_id")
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

    MachineMaster.objects.filter(id=id).delete()

    return redirect("machine_master_list")


@login_required(login_url="signin")
def machine_field_master_view(request):

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role == "2":
        plant = Plant.objects.get(code=selected_plant)
    else:
        plant = employee.plant
    # 🔹 Create
    if request.method == "POST":
        name = request.POST.get("field_name", "").strip().upper()

        if name:
            MachineFieldMaster.objects.create(plant=plant, name=name, is_active=True)
            messages.success(request, "Field Created Successfully")
            return redirect("machine_field_master")

    # 🔹 List
    masters = MachineFieldMaster.objects.filter(plant=plant).order_by("id")

    return render(request, "mbd_machine/add_field_master.html", {"masters": masters})


@login_required
def machine_field_edit(request, id):
    field = get_object_or_404(MachineFieldMaster, id=id)

    if request.method == "POST":
        new_name = request.POST.get("field_name", "").strip().upper()
        if new_name:
            field.name = new_name
            field.save()
            return redirect("machine_field_master")

    return redirect("machine_field_master")


@login_required
def machine_field_delete(request, id):
    field = get_object_or_404(MachineFieldMaster, id=id)

    if request.method == "POST":
        field.delete()

    return redirect("machine_field_master")
