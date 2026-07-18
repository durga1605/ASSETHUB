"""Models for instrument management, including Instrument master data."""

import uuid
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

from Accounts.models import Division, Plant

from .extra import TimeStampedModel

User = get_user_model()


class ManufacturerDetails(TimeStampedModel):
    """Model representing manufacturer master details."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    manufacturer_name = models.CharField(max_length=255, unique=True, null=True)
    manufacturer_id = models.CharField(max_length=50, unique=True, null=True)
    manufacturer_remarks = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.manufacturer_name.upper()

    def save(self, *args, **kwargs):
        if self.manufacturer_name:
            self.manufacturer_name = self.manufacturer_name.upper()

        if self.manufacturer_remarks:
            self.manufacturer_remarks = self.manufacturer_remarks.upper()

        super().save(*args, **kwargs)


class ServiceProviderDetails(TimeStampedModel):
    """Model representing service provider master details."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    service_provider_id = models.CharField(
        max_length=50, unique=True, blank=True, null=True
    )
    service_provider_name = models.CharField(max_length=255, unique=True)
    service_provider_remarks = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.service_provider_name.upper()

    def save(self, *args, **kwargs):
        if self.service_provider_name:
            self.service_provider_name = self.service_provider_name.upper()

        if self.service_provider_remarks:
            self.service_provider_remarks = self.service_provider_remarks.upper()

        super().save(*args, **kwargs)


class CalibrationSupplierDetails(TimeStampedModel):
    """Model representing calibration supplier master details."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    calibration_supplier_id = models.CharField(
        max_length=50, unique=True, blank=True, null=True
    )
    calibration_supplier_name = models.CharField(max_length=255, unique=True)
    calibration_supplier_remarks = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.calibration_supplier_name.upper()

    def save(self, *args, **kwargs):
        if self.calibration_supplier_name:
            self.calibration_supplier_name = self.calibration_supplier_name.upper()

        if self.calibration_supplier_remarks:
            self.calibration_supplier_remarks = (
                self.calibration_supplier_remarks.upper()
            )

        super().save(*args, **kwargs)


class Instrument(TimeStampedModel):
    """Model representing an instrument that requires calibration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    instrument_id = models.CharField(max_length=50)
    instrument_description = models.CharField(max_length=255, null=True)
    name = models.CharField(max_length=200, null=True)
    calibration_date = models.DateField()
    purchase_date = models.DateField()
    part_number = models.CharField(
        max_length=100, null=True, help_text="Enter part number"
    )
    issued_location = models.CharField(max_length=200, null=True)
    manufacturer = models.ForeignKey(
        ManufacturerDetails,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    calibration_supplier = models.ForeignKey(
        CalibrationSupplierDetails,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    service_provider = models.ForeignKey(
        ServiceProviderDetails,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    calibration_frequency = models.PositiveIntegerField(
        help_text="Enter frequency value"
    )

    calibration_unit = models.CharField(
        max_length=10,
        choices=[("days", "Days"), ("months", "Months"), ("years", "Years")],
        default="months",
    )
    is_issued = models.BooleanField(default=False)
    current_location = models.CharField(max_length=200, null=True)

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


class InstrumentCalibrationSOP(TimeStampedModel):
    """Calibration SOP file(s) attached to an instrument."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instrument = models.ForeignKey(
        Instrument,
        on_delete=models.CASCADE,
        related_name="calibration_sop",
    )
    file = models.FileField(upload_to="instrument/calibration_sop/")

    class Meta:
        verbose_name = "Calibration SOP"
        verbose_name_plural = "Calibration SOPs"

    def __str__(self):
        return self.file.name if self.file else str(self.id)


class InstrumentPartGauge(TimeStampedModel):
    """Child part gauge linked to an instrument."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instrument = models.ForeignKey(
        Instrument,
        on_delete=models.CASCADE,
        related_name="part_gauges",
    )
    part_number = models.CharField(max_length=100)
    gauge_name = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        verbose_name = "Part Gauge"
        verbose_name_plural = "Part Gauges"

    def __str__(self):
        return self.gauge_name or self.part_number

    def save(self, *args, **kwargs):
        if self.part_number:
            self.part_number = self.part_number.upper()
        if self.gauge_name:
            self.gauge_name = self.gauge_name.upper()
        super().save(*args, **kwargs)


STATUS_CHOICES = (
    ("PASS", "Pass"),
    ("FAIL", "Fail"),
    ("SERVICE", "Service"),
    ("STO", "STO"),
)


class CalibrationRecord(TimeStampedModel):
    """Model representing a calibration record for an instrument."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    calibrated_by = models.CharField(max_length=200, null=True)
    calibration_location = models.CharField(max_length=200, null=True)
    certificate = models.FileField(upload_to="certificates/", null=True)

    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, null=True, default=True
    )
    reaction_plan = models.CharField(max_length=50, null=True)
    comments = models.TextField(null=True)
    date = models.DateField(default=timezone.now)
    next_calibration_date = models.DateField(null=True)
    is_approved = models.BooleanField(default=False)
    approved_by = models.CharField(max_length=200, null=True)
    approved_at = models.DateTimeField(null=True)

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
        """Return color for status badge based on STATUS_COLOR_MAP."""
        return settings.STATUS_COLOR_MAP.get(self.status, "gray")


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
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    location_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.location_name


class GaugeMaster(TimeStampedModel):
    "" "Model representing a gauge associated with an instrument." ""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, null=True)
    gauge_name = models.CharField(max_length=200)
    location = models.ForeignKey(
        LocationMaster,
        on_delete=models.PROTECT,
        related_name="gauges",
        default=True,
        null=True,  # 👈 TEMPORARY
        # 👈 TEMPORARY
    )
    procedure_file = models.FileField(upload_to="procedure_files/", null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.gauge_name:
            self.gauge_name = self.gauge_name.upper()
        return self.gauge_name


class UserNameMaster(TimeStampedModel):
    """Model representing a user who can request or use instruments."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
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
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    due_date = models.DateField()
    certificate = models.FileField(upload_to="instrument_certificates/", null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.instrument_id


class Vendordetails(TimeStampedModel):
    """Model representing a vendor master with unique vendor code."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    vendor_code = models.CharField(max_length=50, unique=True)
    vendor_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.vendor_code} - {self.vendor_name}"


class InstrumentRequest(TimeStampedModel):
    """Model representing a request to use an instrument."""

    REQUEST_TYPE = (
        ("INHOUSE", "Inhouse"),
        ("VENDOR", "Vendor"),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    request_date = models.DateField(auto_now_add=True)
    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPE,
        default="INHOUSE",
    )
    requested_by = models.CharField(max_length=150)
    location = models.CharField(max_length=200)
    machine_name = models.CharField(max_length=200)
    vendor = models.ForeignKey(
        Vendordetails,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    vendor_person_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )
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
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    issued_by = models.CharField(max_length=150)
    issue_date = models.DateField(auto_now_add=True)

    # snapshot fields (optional but recommended)
    instrument_description = models.TextField(null=True)
    calibration_due_date = models.DateField(null=True)
    last_calibration_date = models.DateField(null=True)
    certificate = models.CharField(max_length=200, null=True)
    part_no = models.CharField(max_length=100, null=True)
    return_date = models.DateTimeField(null=True)
    returned_by = models.CharField(max_length=150, null=True)
    received_date = models.DateTimeField(null=True)
    received_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="received_instruments",
    )

    def __str__(self):
        return f"{self.instrument.instrument_id} issued to {self.request.requested_by}"


class CalibrationMonthPlan(models.Model):
    """Model storing the monthly calibration plan for each instrument."""

    month = models.DateField()
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE)
    planned_date = models.DateField()
    is_completed = models.BooleanField(default=False)
    completed_date = models.DateField(null=True)
    calibration_record = models.ForeignKey(
        CalibrationRecord, null=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("month", "instrument")


class CalibrationMonthCount(models.Model):
    """Persist monthly scheduled counts at start of month."""

    month = models.DateField()
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, null=True)
    division = models.ForeignKey(
        Division, on_delete=models.CASCADE, null=True, blank=True
    )
    scheduled_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("month", "plant", "division")

    def __str__(self):
        plant_code = self.plant.code if self.plant else "ALL"
        division_code = self.division.code if self.division else "ALL"
        return f"{plant_code}/{division_code} {self.month} = {self.scheduled_count}"
