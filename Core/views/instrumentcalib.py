from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.contrib import messages
from ..models import Instrument, CalibrationRequest, CalibrationHistory

# Dashboard view
def calibration_dashboard(request):
    today = timezone.now().date()
    instruments = Instrument.objects.all()
    due = instruments.filter(next_calibration_date__lte=today, status='In Use')
    overdue = instruments.filter(next_calibration_date__lt=today, status='In Use')
    requests = CalibrationRequest.objects.all().order_by('-requested_date')

    context = {
        'instruments': instruments,
        'due': due,
        'overdue': overdue,
        'requests': requests,
    }
    return render(request, 'instrumentcalibration/calib_dashboard.html', context)


# Create Calibration Request
def create_calibration_request(request, instrument_uuid):
    instrument = get_object_or_404(Instrument, uuid=instrument_uuid)
    if request.method == 'POST':
        requested_by = request.POST.get('requested_by')
        remarks = request.POST.get('remarks')

        CalibrationRequest.objects.create(
            instrument=instrument,
            requested_by=requested_by,
            remarks=remarks,
        )
        instrument.status = 'Sent'
        instrument.save()
        messages.success(request, 'Calibration Request Created Successfully!')
        return redirect('calibration_dashboard')

    return render(request, 'instrumentcalibration/createrequest.html', {'instrument': instrument})


# Mark Calibration as Completed
def complete_calibration(request, request_uuid):
    calib_request = get_object_or_404(CalibrationRequest, uuid=request_uuid)
    if request.method == 'POST':
        result = request.POST.get('result')
        calibrated_by = request.POST.get('calibrated_by')
        report = request.FILES.get('report')

        calib_request.status = 'Calibrated'
        calib_request.return_date = timezone.now().date()
        calib_request.calibration_report = report
        calib_request.save()

        instrument = calib_request.instrument
        instrument.last_calibration_date = timezone.now().date()
        instrument.status = 'In Use'
        instrument.save()

        CalibrationHistory.objects.create(
            instrument=instrument,
            calibrated_by=calibrated_by,
            result=result,
            report=report,
            remarks=calib_request.remarks
        )
        messages.success(request, 'Calibration Completed Successfully!')
        return redirect('calibration_dashboard')

    return render(request, 'instrumentcalibration/complete_calibration.html', {'calib_request': calib_request})
