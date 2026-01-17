from django.shortcuts import render, redirect, get_object_or_404
from ..models import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
)
import qrcode
from django.core.files.base import ContentFile
from io import BytesIO
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.db.models import Prefetch
from collections import defaultdict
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
        machine_name = request.POST.get("machine_name", "").strip().upper()
        keys = request.POST.getlist("key[]")
        values = request.POST.getlist("value[]")

        master = MachineMaster.objects.create(machine_name=machine_name)
        for k, v in zip(keys, values):
            if k and v:
                MachineMasterDetail.objects.create(master=master, key=k, value=v)

        for doc_key, _ in doc_types:
            files = request.FILES.getlist(doc_key)
            for f in files:
                MachineDocument.objects.create(master=master, doc_type=doc_key, file=f)

        return redirect("qr_view", pk=master.id)

    return render(
        request,
        "mbd_machine/machine_master.html",
        {"fields": fields, "doc_types": doc_types},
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
