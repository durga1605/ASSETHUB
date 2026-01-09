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
from weasyprint import HTML
from django.db.models import Prefetch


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
        master = MachineMaster.objects.create()

        keys = request.POST.getlist("key[]")
        values = request.POST.getlist("value[]")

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

    if not master.qr_code:

        qr = qrcode.make(request.build_absolute_uri(f"/machine/qr/{master.id}/"))
        buffer = BytesIO()
        qr.save(buffer, format="PNG")

        master.qr_code.save(
            f"{master.id}.png", ContentFile(buffer.getvalue()), save=True
        )

    return render(request, "mbd_machine/qr_view.html", {"master": master})


def pdf_view(request, pk):
    master = get_object_or_404(MachineMaster, pk=pk)

    html_string = render_to_string("mbd_machine/pdf_template.html", {"master": master})

    pdf = HTML(string=html_string).write_pdf()

    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = 'inline; filename="machine_details.pdf"'
    return response


def machine_master_list(request):
    masters = MachineMaster.objects.prefetch_related(
        Prefetch("details", queryset=MachineMasterDetail.objects.all())
    ).order_by("-created_at")

    # Extract UIN from key-value pairs
    data = []
    for m in masters:
        uin = "-"
        for d in m.details.all():
            if d.key.strip().lower() in ["uin", "uin no", "uin number"]:
                uin = d.value
                break

        data.append(
            {
                "id": m.id,
                "uin": uin,
                "created_at": m.created_at,
            }
        )

    return render(request, "mbd_machine/machine_list.html", {"data": data})
