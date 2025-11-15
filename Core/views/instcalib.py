from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta
from ..models import Instrument, CalibrationRecord
from django.contrib import messages
from django.http import JsonResponse


def instrument_list(request):
    instruments = Instrument.objects.all()
    return render(
        request, "instrumentcalib/instrument_list.html", {"instruments": instruments}
    )


def add_instrument(request):
    if request.method == "POST":
        inst_id = request.POST["instrument_id"]

        if Instrument.objects.filter(instrument_id=inst_id).exists():
            messages.error(request, "Instrument ID already exists!")
            return redirect("add_instrument")

        Instrument.objects.create(
            instrument_id=inst_id,
            name=request.POST["name"],
            purchase_date=request.POST["purchase_date"],
            calibration_frequency=request.POST["frequency"],
        )
        return redirect("instrument_list")

    return render(request, "instrumentcalib/add_instrument.html")


def upcoming_calibration(request):
    today = timezone.now().date()
    upcoming = []

    for instrument in Instrument.objects.all():
        next_date = instrument.next_calibration_date()
        if next_date <= today + timedelta(days=30):
            upcoming.append({"instrument": instrument, "date": next_date})

    return render(
        request, "instrumentcalib/upcoming_calib.html", {"upcoming": upcoming}
    )


def calibrate_instrument(request, inst_id):
    instrument = get_object_or_404(Instrument, id=inst_id)

    if request.method == "POST":
        record = CalibrationRecord.objects.create(
            instrument=instrument,
            calibrated_by=request.POST["calibrated_by"],
            calibration_location=request.POST["location"],
            master_details=request.POST["master_details"],
            status=request.POST["status"],
            date=request.POST["date"],
            certificate=request.FILES.get("certificate"),
        )

        return redirect("instrument_history", id=instrument.id)

    return render(
        request, "instrumentcalib/calibrate_instrument.html", {"instrument": instrument}
    )


def instrument_history(request, inst_id):
    instrument = get_object_or_404(Instrument, id=inst_id)
    history = instrument.calibrationrecord_set.exclude(status="FAIL").order_by("-date")
    return render(
        request,
        "instrumentcalib/history.html",
        {"instrument": instrument, "history": history},
    )


def rejection_list(request):
    rejected = CalibrationRecord.objects.filter(status="FAIL").order_by("-date")
    return render(
        request, "instrumentcalib/rejection_list.html", {"rejected": rejected}
    )


def check_instrument_id(request):
    instrument_id = request.GET.get("instrument_id", "").strip()
    exists = Instrument.objects.filter(instrument_id=instrument_id).exists()
    return JsonResponse({"exists": exists})
