from django.shortcuts import render, redirect, get_object_or_404
from ..models import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
)
import qrcode
import requests
import time
import traceback
from django.core.files.base import ContentFile
from io import BytesIO
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.contrib import messages
from django.urls import reverse
from django.conf import settings


def create_machine_master(request):
    doc_types = [
        ("manual", "Machine Manual"),
        ("jh", "JH Sheet"),
        ("validation", "Mfg Validation Report"),
        ("spares", "Critical Spares List"),
        ("pm", "PM Check List"),
        ("sop", "SOPs"),
    ]

    fields = MachineFieldMaster.objects.filter(is_active=True)

    if request.method == "POST":
        try:
            # =====================================================
            # 1️⃣ CREATE MACHINE MASTER (LOCAL DB)
            # =====================================================
            machine_name = request.POST.get("machine_name", "").strip().upper()
            machine_id = request.POST.get("machine_id", "").strip().upper()
            installation_date = request.POST.get("installation_date")

            keys = request.POST.getlist("key[]")
            values = request.POST.getlist("value[]")

            master = MachineMaster.objects.create(
                machine_name=machine_name,
                machine_unique_id=machine_id,
                installation_date=installation_date,
            )

            for k, v in zip(keys, values):
                if k and v:
                    MachineMasterDetail.objects.create(master=master, key=k, value=v)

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
                        master=master,
                        doc_type=doc_key,
                        file=file,
                        file_id=file_id,
                    )

                    # Check processing status
                    status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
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

            MachineMaster.objects.filter(id=master.id).update(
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


def machine_master_list(request):
    data = []

    masters = MachineMaster.objects.prefetch_related("details")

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


def machine_pdf_operator_view(request):
    if request.method == "POST":
        machine_qr = request.POST.get("machineQR", "").strip()

        detail = (
            MachineMasterDetail.objects.select_related("master")
            .filter(key__icontains="uin", value=machine_qr)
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
