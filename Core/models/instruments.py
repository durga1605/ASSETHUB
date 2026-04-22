"""Models for instrument management, including Instrument master data."""

from datetime import timedelta, datetime
import uuid


from dateutil.relativedelta import relativedelta
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model
from Accounts.models import Division, Plant
from .extra import TimeStampedModel


User = get_user_model()


class Instrument(TimeStampedModel):
    """Model representing an instrument that requires calibration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    instrument_id = models.CharField(max_length=50)
    instrument_description = models.CharField(max_length=255, null=True, blank=True)
    name = models.CharField(max_length=200, null=True)
    calibration_date = models.DateField()
    purchase_date = models.DateField()
    part_number = models.CharField(
        max_length=100, null=True, blank=True, help_text="Enter part number"
    )
    issued_location = models.CharField(max_length=200, null=True, blank=True)
    calibration_frequency = models.PositiveIntegerField(
        help_text="Enter frequency value"
    )

    calibration_unit = models.CharField(
        max_length=10,
        choices=[("days", "Days"), ("months", "Months"), ("years", "Years")],
        default="months",
    )
    is_issued = models.BooleanField(default=False)
    current_location = models.CharField(max_length=200, null=True, blank=True)

    def next_calibration_date(self):
        """
        Calculate next calibration date based on:
        - last PASS record, or
        - purchase_date
        Using unit (days/months/years)
        """
        last_record = (
            self.calibrationrecord_set.filter(status="PASS").order_by("-date").first()
        )

        base_date = last_record.date if last_record else self.calibration_date

        if self.calibration_unit == "days":
            return base_date + timedelta(days=self.calibration_frequency)
        if self.calibration_unit == "months":
            return base_date + relativedelta(months=self.calibration_frequency)
        if self.calibration_unit == "years":
            return base_date + relativedelta(years=self.calibration_frequency)

        return None

    def save(self, *args, **kwargs):
        if self.instrument_id:
            self.instrument_id = self.instrument_id.upper()
        if self.name:
            self.name = self.name.upper()
        if self.part_number:
            self.part_number = self.part_number.upper()
        if self.issued_location:
            self.issued_location = self.issued_location.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.instrument_id


STATUS_CHOICES = (
    ("PASS", "Pass"),
    ("FAIL", "Fail"),
    ("SERVICE", "Service"),
    ("STO", "STO"),
)


class CalibrationRecord(TimeStampedModel):
    """Model representing a calibration record for an instrument."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    calibrated_by = models.CharField(max_length=200, null=True)
    calibration_location = models.CharField(max_length=200, null=True)
    certificate = models.FileField(upload_to="certificates/", null=True, blank=True)

    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, null=True, default=True
    )
    reaction_plan = models.CharField(max_length=50, null=True, blank=True)
    comments = models.TextField(blank=True, null=True)
    date = models.DateField(default=timezone.now)
    next_calibration_date = models.DateField(blank=True, null=True)
    is_approved = models.BooleanField(default=False)
    approved_by = models.CharField(max_length=200, blank=True, null=True)
    approved_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        # 🔹 Normalize date if string
        if isinstance(self.date, str):
            self.date = datetime.strptime(self.date, "%Y-%m-%d").date()

        # 🔹 Force CAPS for text fields
        if self.calibrated_by:
            self.calibrated_by = self.calibrated_by.upper()

        if self.calibration_location:
            self.calibration_location = self.calibration_location.upper()

        if self.status:
            self.status = self.status.upper()

        if self.comments:
            self.comments = self.comments.upper()

        # 🔹 Auto-calculate next calibration date (only if missing)
        if not self.next_calibration_date and self.instrument:
            unit = self.instrument.calibration_unit
            freq = self.instrument.calibration_frequency

            if unit == "days":
                self.next_calibration_date = self.date + timedelta(days=freq)
            elif unit == "months":
                self.next_calibration_date = self.date + relativedelta(months=freq)
            elif unit == "years":
                self.next_calibration_date = self.date + relativedelta(years=freq)

        super().save(*args, **kwargs)

    def badge_color(self):
        """Return a color code based on the calibration status."""
        return {
            "PASS": "green",
            "FAIL": "red",
            "SERVICE": "yellow",
            "STO": "orange",
        }.get(self.status, "gray")


class CalibrationMasterDetail(TimeStampedModel):
    """Model representing a key-value detail for a calibration record."""

    calibration = models.ForeignKey(
        CalibrationRecord, on_delete=models.CASCADE, related_name="master_details_list"
    )
    detail = models.CharField(max_length=255)

    def __str__(self):
        return self.detail


class CalibrationMasterFile(TimeStampedModel):
    """Model representing a file associated with a calibration record."""

    calibration = models.ForeignKey(
        CalibrationRecord, on_delete=models.CASCADE, related_name="master_files"
    )
    file = models.FileField(upload_to="calibration/master_files/")

    def __str__(self):
        return self.file.name


class LocationMaster(TimeStampedModel):
    """Model representing a location where instruments are used or stored."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    location_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.location_name


class GaugeMaster(TimeStampedModel):
    "" "Model representing a gauge associated with an instrument." ""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    gauge_name = models.CharField(max_length=200)
    location = models.ForeignKey(
        LocationMaster,
        on_delete=models.PROTECT,
        related_name="gauges",
        default=True,
        null=True,  # 👈 TEMPORARY
        blank=True,  # 👈 TEMPORARY
    )
    procedure_file = models.FileField(
        upload_to="procedure_files/", null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.gauge_name:
            self.gauge_name = self.gauge_name.upper()
        return self.gauge_name


class UserNameMaster(TimeStampedModel):
    """Model representing a user who can request or use instruments."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    username = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.username:
            self.username = self.username.upper()
        return self.username


class InstrumentMaster(TimeStampedModel):
    """Model representing the master record for an instrument."""

    instrument_id = models.CharField(max_length=100)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    due_date = models.DateField()
    certificate = models.FileField(
        upload_to="instrument_certificates/", blank=True, null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.instrument_id


class InstrumentRequest(TimeStampedModel):
    """Model representing a request to use an instrument."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    request_date = models.DateField(auto_now_add=True)

    requested_by = models.CharField(max_length=150)
    location = models.CharField(max_length=200)
    machine_name = models.CharField(max_length=200)

    status = models.CharField(
        max_length=20,
        choices=[
            ("REQUESTED", "Requested"),
            ("ISSUED", "Issued"),
            ("RETURNED", "Returned"),
        ],
        default="REQUESTED",
    )

    def __str__(self):
        return f"{self.instrument.instrument_id} - {self.requested_by}"


class InstrumentIssue(TimeStampedModel):
    """Model representing the issuance of an instrument based on a request."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    request = models.ForeignKey(InstrumentRequest, on_delete=models.CASCADE)
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, blank=True, null=True
    )
    issued_by = models.CharField(max_length=150)
    issue_date = models.DateField(auto_now_add=True)

    # snapshot fields (optional but recommended)
    instrument_description = models.TextField(blank=True, null=True)
    calibration_due_date = models.DateField(blank=True, null=True)
    last_calibration_date = models.DateField(blank=True, null=True)
    certificate = models.CharField(max_length=200, blank=True, null=True)
    part_no = models.CharField(max_length=100, blank=True, null=True)
    return_date = models.DateTimeField(null=True, blank=True)
    returned_by = models.CharField(max_length=150, null=True, blank=True)
    received_date = models.DateTimeField(null=True, blank=True)
    received_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_instruments",
    )

    def __str__(self):
        return f"{self.instrument.instrument_id} issued to {self.request.requested_by}"
