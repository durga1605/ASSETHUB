"""Models for tray calibration management."""

import uuid
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from django.db import models

from Accounts.models import Division, Plant

from .extra import TimeStampedModel

TRAY_CLEANING_UNIT_CHOICES = [
    ("days", "Days"),
    ("months", "Months"),
    ("years", "Years"),
]


class TrayTypeMaster(TimeStampedModel):
    """Master list of tray types per plant/division."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    tray_type = models.CharField(
        max_length=100,
        verbose_name="Tray Type",
        help_text="Enter tray type name (e.g. HEAT TREATMENT, MESH, BASKET)",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tray Type Master"
        verbose_name_plural = "Tray Type Masters"
        ordering = ["tray_type"]

    def save(self, *args, **kwargs):
        if self.tray_type:
            self.tray_type = self.tray_type.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.tray_type


class TrayLocationMaster(TimeStampedModel):
    """Master list of tray issued locations per plant/division."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    location_name = models.CharField(
        max_length=200,
        verbose_name="Location Name",
        help_text="Enter tray issued location name",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tray Location Master"
        verbose_name_plural = "Tray Location Masters"
        ordering = ["location_name"]

    def save(self, *args, **kwargs):
        if self.location_name:
            self.location_name = self.location_name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.location_name


class TrayCleanedByMaster(TimeStampedModel):
    """Master list of personnel who perform tray cleaning/calibration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    name = models.CharField(
        max_length=150,
        verbose_name="Name",
        help_text="Name of the person performing tray calibration",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tray Cleaned By Master"
        verbose_name_plural = "Tray Cleaned By Masters"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class TrayStatusMaster(TimeStampedModel):
    """Master list of calibration statuses for trays."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    status_name = models.CharField(
        max_length=100,
        verbose_name="Status Name",
        help_text="Calibration status (e.g. PASS, FAIL, SERVICE)",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tray Status Master"
        verbose_name_plural = "Tray Status Masters"
        ordering = ["status_name"]

    def save(self, *args, **kwargs):
        if self.status_name:
            self.status_name = self.status_name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.status_name


class TrayCalibration(TimeStampedModel):
    """Model representing a tray that requires periodic cleaning/calibration."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    tray_type = models.ForeignKey(
        TrayTypeMaster,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Tray Type",
        help_text="Select tray type from master",
    )
    tray_no = models.CharField(
        max_length=50,
        verbose_name="Tray No",
        help_text="Unique tray number identifier",
    )
    tray_part_no = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="Tray Part No",
        help_text="Part number of the tray",
    )
    purchase_date = models.DateField(
        verbose_name="Purchase Date",
        help_text="Date tray was purchased",
    )
    last_cleaning_date = models.DateField(
        verbose_name="Last Cleaning Date",
        help_text="Date of last cleaning",
    )
    tray_calibration_frequency = models.PositiveIntegerField(
        verbose_name="Tray Calibration Frequency",
        help_text="Enter numeric frequency value",
    )
    tray_calibration_unit = models.CharField(
        max_length=10,
        choices=TRAY_CLEANING_UNIT_CHOICES,
        default="months",
        verbose_name="Frequency Unit",
    )
    next_cleaning_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Next Cleaning Date",
        help_text="Auto-calculated from last cleaning date + frequency",
    )
    tray_issued_location = models.ForeignKey(
        TrayLocationMaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Tray Issued Location",
        help_text="Location where tray is currently issued",
    )
    tray_weight_kg = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Tray Weight (Kg)",
        help_text="Weight of the tray in kilograms",
    )
    tray_dimension = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="Tray Dimension",
        help_text="Enter tray dimensions (e.g. 10x20x5)",
    )
    tray_photo = models.ImageField(
        upload_to="tray_calibration/photos/",
        null=True,
        blank=True,
        verbose_name="Tray Photo",
        help_text="Upload tray photo",
    )

    class Meta:
        verbose_name = "Tray Calibration"
        verbose_name_plural = "Tray Calibrations"
        ordering = ["-created_at"]

    def calculate_next_cleaning_date(self):
        """Calculate the next cleaning date based on the last cleaning date and frequency."""
        base = self.last_cleaning_date

        if isinstance(base, str):
            base = datetime.strptime(base, "%Y-%m-%d").date()

        if not base:
            return None

        freq = self.tray_calibration_frequency

        if self.tray_calibration_unit == "days":
            return base + timedelta(days=freq)

        if self.tray_calibration_unit == "months":
            return base + relativedelta(months=freq)

        if self.tray_calibration_unit == "years":
            return base + relativedelta(years=freq)

        return None

    def save(self, *args, **kwargs):
        if self.tray_no:
            self.tray_no = self.tray_no.upper()
        if self.tray_part_no:
            self.tray_part_no = self.tray_part_no.upper()
        # Auto-compute next_cleaning_date
        if self.last_cleaning_date and self.tray_calibration_frequency:
            self.next_cleaning_date = self.calculate_next_cleaning_date()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.tray_no


class TrayCleaningRecord(TimeStampedModel):
    """Record of each tray calibration/cleaning event."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    tray = models.ForeignKey(
        TrayCalibration,
        on_delete=models.CASCADE,
        related_name="cleaning_records",
        verbose_name="Tray",
    )
    cleaned_by = models.ForeignKey(
        TrayCleanedByMaster,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Calibrated By",
        help_text="Person who performed the calibration",
    )
    issued_location = models.ForeignKey(
        TrayLocationMaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Issued Location",
    )
    calibration_date = models.DateField(
        verbose_name="Calibration Date",
        help_text="Date calibration was performed",
    )
    status = models.ForeignKey(
        TrayStatusMaster,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Status",
    )
    comments = models.TextField(
        null=True,
        blank=True,
        verbose_name="Comments",
    )
    certificate = models.FileField(
        upload_to="tray_calibration/certificates/",
        null=True,
        blank=True,
        verbose_name="Certificate / Report",
        help_text="Upload certificate or report (max 7 MB)",
    )
    weight_before_calibration = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Weight Before Calibration (Kg)",
    )
    weight_after_calibration = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Weight After Calibration (Kg)",
    )
    is_approved = models.BooleanField(default=False)
    approved_by = models.CharField(max_length=200, null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Tray Cleaning Record"
        verbose_name_plural = "Tray Cleaning Records"
        ordering = ["-calibration_date"]

    def save(self, *args, **kwargs):
        if self.comments:
            self.comments = self.comments.upper()

        if isinstance(self.calibration_date, str):
            self.calibration_date = datetime.strptime(
                self.calibration_date, "%Y-%m-%d"
            ).date()

        super().save(*args, **kwargs)

        if self.tray and self.calibration_date:
            self.tray.last_cleaning_date = self.calibration_date
            self.tray.save(update_fields=["last_cleaning_date", "next_cleaning_date"])

    def __str__(self):
        return f"{self.tray.tray_no} - {self.calibration_date}"


class TrayMonthPlan(models.Model):
    """Monthly calibration plan entry for each tray."""

    month = models.DateField(
        help_text="First day of the month this plan covers",
    )
    tray = models.ForeignKey(
        TrayCalibration,
        on_delete=models.CASCADE,
        related_name="month_plans",
        verbose_name="Tray",
    )
    planned_date = models.DateField(
        verbose_name="Planned Cleaning Date",
    )
    is_completed = models.BooleanField(default=False)
    completed_date = models.DateField(null=True, blank=True)
    cleaning_record = models.ForeignKey(
        TrayCleaningRecord,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="month_plans",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tray Month Plan"
        verbose_name_plural = "Tray Month Plans"
        unique_together = ("month", "tray")
        ordering = ["month", "planned_date"]

    def __str__(self):
        return f"{self.tray.tray_no} — {self.month}"


class TrayMonthCount(models.Model):
    """Persisted monthly scheduled tray count per plant/division."""

    month = models.DateField(
        help_text="First day of the month",
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    scheduled_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tray Month Count"
        verbose_name_plural = "Tray Month Counts"
        unique_together = ("month", "plant", "division")

    def __str__(self):
        plant_code = self.plant.code if self.plant else "ALL"
        div_code = self.division.code if self.division else "ALL"
        return f"{plant_code}/{div_code} {self.month} = {self.scheduled_count}"


class StockLocation(TimeStampedModel):
    """Master list of stock locations for tray issuance."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    location_name = models.CharField(
        max_length=200,
        verbose_name="Location Name",
        help_text="Enter stock location name",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Stock Location"
        verbose_name_plural = "Stock Locations"
        ordering = ["location_name"]

    def save(self, *args, **kwargs):
        if self.location_name:
            self.location_name = self.location_name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.location_name


class StoreWiseTraystock(TimeStampedModel):
    """Stock-wise tray quantity tracking per tray type and location."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        null=True,
        verbose_name="Plant",
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Division",
    )
    tray_type = models.ForeignKey(
        TrayTypeMaster,
        on_delete=models.CASCADE,
        verbose_name="Tray Type",
        help_text="Select tray type from master",
    )
    date = models.DateField(auto_now_add=True, verbose_name="Date")
    opening_qty = models.PositiveIntegerField(
        verbose_name="Opening Quantity",
        help_text="Opening stock quantity",
    )
    issued_qty = models.PositiveIntegerField(
        verbose_name="Issued Quantity",
        help_text="Quantity issued",
    )
    received_qty = models.PositiveIntegerField(
        verbose_name="Received Quantity",
        help_text="Quantity received",
    )
    closing_qty = models.PositiveIntegerField(
        verbose_name="Closing Quantity",
        help_text="Closing stock quantity",
    )
    issued_location = models.ForeignKey(
        StockLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Issued Location",
        help_text="Location where tray is issued",
    )

    class Meta:
        verbose_name = "Stock Wise Tray"
        verbose_name_plural = "Stock Wise Trays"
        ordering = ["-created_at"]

    def __str__(self):
        location_name = (
            self.issued_location.location_name if self.issued_location else "N/A"
        )
        return f"{self.tray_type.tray_type} - {location_name}"
