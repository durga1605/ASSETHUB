"""Core app models for assets, services, machines, and calibration."""

import uuid
from datetime import date
import qrcode
from io import BytesIO

from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone
from django.utils.timezone import now
from dateutil.relativedelta import relativedelta
from django.core.files import File
from datetime import timedelta, datetime

from Accounts.models import Plant, Division

User = get_user_model()


class TimeStampedModel(models.Model):
    """Abstract base class that provides timestamp fields."""

    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        """Meta options for TimeStampedModel (abstract base class)."""

        abstract = True


class AssetLogs(models.Model):
    """Represents logs for the Asset Management System."""

    timestamp = models.DateTimeField(auto_now_add=True, editable=False)
    ip = models.GenericIPAddressField(editable=False)
    user = models.ForeignKey(
        User, on_delete=models.DO_NOTHING, editable=False, null=True
    )
    path = models.URLField(null=True)
    level = models.CharField(max_length=20, editable=False)
    message = models.TextField(editable=False)

    class Meta:
        """Meta options for QmsLogs model."""

        verbose_name = "Asset Log"
        verbose_name_plural = "Asset Logs"

    @classmethod
    def log(cls, request, level, message):
        """Create a new QmsLogs entry from a request, log level, and message."""
        ip_add = request.META.get("HTTP_X_FORWARDED_FOR", "") or request.META.get(
            "REMOTE_ADDR", ""
        )
        user = request.user if request.user.is_authenticated else None
        path = request.build_absolute_uri(request.path)

        cls.objects.create(
            ip=ip_add,
            user=user,
            path=path,
            level=level,
            message=message,
        )


class Asset(models.Model):
    """Model representing an asset with operator document metadata."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    machine_id = models.CharField(max_length=250, unique=True)
    machine_type = models.CharField(max_length=100)
    install_date = models.DateField()
    maint_date = models.DateField()
    maintenance_date = models.DateField(null=True, blank=True)
    min_power = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    max_power = models.DecimalField(max_digits=10, decimal_places=2)
    qr_code = models.ImageField(upload_to="qr_codes/", blank=True, null=True)
    operator_id = models.CharField(max_length=100, null=True, blank=True)
    machine_model_no = models.CharField(max_length=100, null=True, blank=True)
    operator_created_at = models.DateTimeField(default=timezone.now)
    collection_id = models.CharField(max_length=100, null=True, blank=True)

    def save(self, *args, **kwargs):

        if self.machine_type:
            self.machine_type = self.machine_type.strip().upper()

        is_new = self._state.adding

        super().save(*args, **kwargs)  # Save first to get ID

        # Generate QR only once
        if is_new and not self.qr_code:

            qr_url = reverse("asset_qr_view", kwargs={"asset_id": self.id})

            qr_img = qrcode.make(qr_url)
            buffer = BytesIO()
            qr_img.save(buffer, format="PNG")
            buffer.seek(0)

            self.qr_code.save(
                f"{self.machine_id}_qr.png",
                File(buffer),
                save=False,
            )

            super().save(update_fields=["qr_code"])


class AssetDetail(models.Model):
    asset = models.ForeignKey(Asset, related_name="details", on_delete=models.CASCADE)
    key = models.CharField(max_length=200)
    value = models.TextField()

    def __str__(self):
        return f"{self.key}: {self.value}"


def machine_file_upload_path(instance, filename):
    """
    Store files under:
    operator_docs/<machine_id>/<filename>
    """
    if instance.asset and instance.asset.machine_id:
        return f"operator_docs/{instance.asset.machine_id}/{filename}"

    # fallback (should not normally happen)
    return f"operator_docs/unassigned/{filename}"


class MachineFile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    asset = models.ForeignKey(
        Asset,
        related_name="files",
        on_delete=models.CASCADE,
    )

    file = models.FileField(upload_to=machine_file_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_id = models.CharField(max_length=250, null=True, blank=True)

    def __str__(self):
        return f"{self.asset.machine_id} - {self.file.name}"


class ServiceRequest(models.Model):
    """Model representing a service request."""

    PRIORITY_CHOICES = [
        ("Low", "Low"),
        ("Medium", "Medium"),
        ("High", "High"),
    ]
    STATUS_CHOICES = [
        ("Created", "Created"),
        ("In Progress", "In Progress"),
        ("Completed", "Completed"),
    ]
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="service_requests",
        blank=True,
        null=True,
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_started = models.BooleanField(default=False)
    service_number = models.CharField(max_length=100, default="SR-0000")
    machine_id = models.CharField(max_length=100, default="UNKNOWN")
    machine_name = models.CharField(max_length=255)
    error_date = models.DateTimeField(null=True, blank=True)
    requested_date = models.DateField()
    schedule_date = models.DateTimeField(null=True, blank=True)
    completed_date = models.DateField(null=True, blank=True)
    machine_status = models.CharField(max_length=50, null=True, blank=True)
    comments = models.TextField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    image = models.ImageField(upload_to="service_request_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    duration = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    in_progress_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def get_all_status_durations(self):
        """Return a dictionary with durations for each status (created, in progress, completed)."""
        current = now()
        durations = {"created": None, "in_progress": None, "completed": None}

        def format_duration(delta):
            if not delta:
                return None
            total_minutes = delta.total_seconds() / 60
            if total_minutes < 1:
                return "less than a minute"
            if total_minutes < 60:
                return f"{int(total_minutes)} minute(s)"
            if total_minutes < 1440:
                return f"{total_minutes / 60:.1f} hour(s)"
            else:
                return f"{total_minutes / 1440:.1f} day(s)"

        if self.created_at:
            end_created = self.in_progress_at or self.completed_at or current
            durations["created"] = format_duration(end_created - self.created_at)

        if self.in_progress_at:
            end_progress = self.completed_at or current
            durations["in_progress"] = format_duration(
                end_progress - self.in_progress_at
            )

        if self.completed_at:
            durations["completed"] = format_duration(current - self.completed_at)

        return durations

    def save(self, *args, **kwargs):
        """Override save to set completed_at and completed_date if status is completed."""
        if self.status.lower() == "completed":
            if not self.completed_at:
                self.completed_at = now()
            if not self.completed_date:
                self.completed_date = now().date()
        super().save(*args, **kwargs)

    def mark_in_progress(self):
        """Mark the service request as in progress and set in_progress_at."""
        print("📌 mark_in_progress called")
        if self.status == "Created":
            self.status = "In Progress"
        if not self.in_progress_at:
            self.in_progress_at = now()
        self.save(update_fields=["status", "in_progress_at"])

    def __str__(self):
        """String representation of the service request."""
        return f"Image uploaded on {self.uploaded_at}"


class ServiceTask(models.Model):
    """Model representing a service task."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="service_task",
        blank=True,
        null=True,
    )
    service_request = models.ForeignKey(
        ServiceRequest, related_name="tasks", on_delete=models.CASCADE
    )
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    status_before = models.CharField(max_length=100)
    status_after = models.CharField(max_length=100)
    total_hours = models.FloatField(default=0)
    # technician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    comments = models.TextField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"Task for {self.service_request.machine_id} "


class ServiceTaskImage(models.Model):
    """Model representing an image for a service task."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="service_taskimage",
        blank=True,
        null=True,
    )
    service_task = models.ForeignKey(
        "ServiceTask", related_name="images", on_delete=models.CASCADE
    )
    image = models.ImageField(upload_to="service_task_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for task {self.service_task.id} uploaded on {self.uploaded_at}"


class PowerConsumption(models.Model):
    """Model representing power consumption for a machine."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    machine = models.ForeignKey(
        Asset, on_delete=models.CASCADE
    )  # changed from Machine to Asset
    date = models.DateField()
    power_kwh = models.FloatField()

    def __str__(self):
        return f"{self.machine.machine_id} - {self.date} - {self.power_kwh} kWh"


class PowerConsumptionLiveData(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        Asset, on_delete=models.CASCADE, related_name="power_consumptions"
    )
    power_kwh = models.DecimalField(max_digits=10, decimal_places=2)
    timestamp = models.DateTimeField(default=timezone.now)
    cost_per_unit = models.DecimalField(max_digits=6, decimal_places=4, default=60.73)
    running_hours = models.FloatField(default=0)

    class Meta:
        ordering = ["-timestamp"]

    @property
    def cost(self):
        return float(self.power_kwh) * float(self.cost_per_unit)

    def __str__(self):
        return f"{self.asset.machine_id} - {self.power_kwh} kWh"


class CalibrationTool(models.Model):
    """Model representing a calibration tool."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tool_name = models.CharField(max_length=100)
    tool_id = models.CharField(max_length=50, unique=True)
    purchase_date = models.DateField()
    calibration_frequency = models.PositiveIntegerField(
        help_text="Enter value as per unit"
    )
    calibration_unit = models.CharField(
        max_length=10,
        choices=[("days", "Days"), ("months", "Months"), ("years", "Years")],
        default="months",
    )
    next_calibration_date = models.DateField(null=True, blank=True)
    actual_calibration_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.tool_name


class ToolCalibration(models.Model):
    """Model representing a calibration record for a tool."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tool = models.ForeignKey(CalibrationTool, on_delete=models.CASCADE)
    calibrated_by = models.CharField(max_length=100)
    calibration_date = models.DateField(default=date.today)
    next_calibration_date = models.DateField()
    location = models.CharField(max_length=100)
    remarks = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="calibration_images/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class WeeklyPowerUsage(models.Model):
    """Model representing a weekly power usage for a machine."""

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE)
    week_start = models.DateField()
    average_power = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.asset.machine_id} - {self.week_start}"


def generate_report_no():
    """Generate the next unique report register number for MetallurgyTicket."""
    last = MetallurgyTicket.objects.order_by("id").last()
    if not last:
        return "OS-E-01"
    last_no = int(last.report_register_no.split("-")[-1])
    return f"OS-E-{str(last_no + 1).zfill(2)}"


class MetallurgyTicket(models.Model):
    """Model representing a metallurgy ticket/report."""

    STATUS_CHOICES = [
        ("created", "Created"),
        ("received", "Received"),
        ("solved", "Solved"),
    ]
    SURFACE_SCALE_CHOICES = [
        ("HRC", "HRC"),
        ("HV", "HV"),
        ("HRA", "HRA"),
    ]
    CORE_SCALE_CHOICES = [
        ("HRC", "HRC"),
        ("HV", "HV"),
    ]
    BATCH_QTY_CHOICE = [
        ("Kg's", "Kg's"),
        ("No's", "No's"),
    ]
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_tickets",
        blank=True,
        null=True,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="created")
    date = models.DateField(default=timezone.now)
    shift = models.CharField(max_length=5, default="I")
    report_register_no = models.CharField(
        max_length=55,
        default=generate_report_no,
    )
    received_from = models.CharField(max_length=100, default="GEAR INWARD")
    part_number = models.CharField(max_length=50)
    part_name = models.CharField(max_length=100, null=True)
    sampling_qty = models.IntegerField()
    # iom_ref_no = models.CharField(max_length=100)
    process = models.CharField(max_length=100)
    vendor_details = models.CharField(max_length=100)
    batch_number = models.CharField(max_length=50)
    batch_qty = models.IntegerField()
    batch_qty_scale = models.CharField(
        max_length=5, choices=BATCH_QTY_CHOICE, default="Kg's"
    )
    material_grade = models.CharField(max_length=100, null=True, blank=True)
    customer_email = models.EmailField(null=True, blank=True)
    result = models.CharField(max_length=55, default="OK")
    inspected_by = models.CharField(max_length=100)
    # inspected_date = models.DateField(default=timezone.now)
    verified_by = models.CharField(max_length=100, null=True, blank=True)
    approved_by = models.CharField(max_length=100, null=True, blank=True)
    report_pdf = models.FileField(upload_to="met_reports/", null=True, blank=True)
    remarks = models.TextField(blank=True)
    sheet_json = models.JSONField(null=True, blank=True)
    reference_no = models.CharField(max_length=50, blank=True, null=True)
    qr_generated = models.BooleanField(default=False)
    qr_code_image = models.ImageField(upload_to="qr_codes/", null=True, blank=True)
    spec_surface_min = models.CharField(max_length=100, null=True, blank=True)
    spec_surface_max = models.CharField(max_length=100, null=True, blank=True)
    spec_surface_scale = models.CharField(
        max_length=3, choices=SURFACE_SCALE_CHOICES, default="HRC"
    )
    spec_core_min = models.CharField(max_length=100, null=True, blank=True)
    spec_core_max = models.CharField(max_length=100, null=True, blank=True)
    spec_core_scale = models.CharField(
        max_length=3, choices=CORE_SCALE_CHOICES, default="HRC"
    )
    spec_casedepth_min = models.CharField(max_length=100, null=True, blank=True)
    spec_casedepth_max = models.CharField(max_length=100, null=True, blank=True)
    spec_casedepth_scale = models.CharField(max_length=2, default="mm")
    case_micro_spec = models.CharField(max_length=100, null=True, blank=True)
    core_micro_spec = models.CharField(max_length=100, null=True, blank=True)
    spec_gbo = models.CharField(max_length=100, null=True, blank=True)
    spec_carbide = models.CharField(max_length=100, null=True, blank=True)

    part_drawing = models.FileField(upload_to="part_drawings/", blank=True, null=True)

    def __str__(self):
        """Return the report register number as string representation."""
        return self.report_register_no

    def save(self, *args, **kwargs):
        if self.pk:  # Existing ticket
            old_status = MetallurgyTicket.objects.get(pk=self.pk).status
            if old_status == "solved" and self.status in ["created", "received"]:
                raise ValueError(
                    "Cannot change status from 'solved' to a previous state."
                )
        super().save(*args, **kwargs)


class MetallurgyReport(models.Model):
    """Model representing the detailed metallurgical inspection report linked to a ticket."""

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_reports",
        blank=True,
        null=True,
    )
    ticket = models.OneToOneField(
        MetallurgyTicket, on_delete=models.CASCADE, related_name="report"
    )
    # Hardness values
    surface_hardness = models.CharField(max_length=50)
    core_hardness = models.CharField(max_length=50)
    effective_case_depth = models.CharField(max_length=50)

    # Traverse observation points like R1, R2, S1, S2...
    traverse_values = models.JSONField(default=dict)  # {"R1": 61.5, "S1": 59.8, ...}
    inspected_date = models.DateField(default=timezone.now)
    # Microstructure photos
    micro_photo_case = models.ImageField(
        upload_to="metallurgy/photos/", null=True, blank=True
    )
    micro_photo_core = models.ImageField(
        upload_to="metallurgy/photos/", null=True, blank=True
    )
    micro_other = models.ImageField(
        upload_to="metallurgy/photos/", null=True, blank=True
    )

    observation_table = models.JSONField(blank=True, null=True)

    # Final Judgement
    disposition = models.CharField(
        max_length=20,
        choices=[
            ("Completed", "Completed"),
            ("In Progress", "In Progress"),
            ("Hold", "Hold"),
        ],
    )
    remarks = models.TextField(blank=True, null=True)
    cut_off_value = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=500,
        help_text="Cut off value for case depth graph",
    )
    instruments_used = models.JSONField(
        default=list, help_text="List of instruments used during inspection"
    )
    case_micro = models.CharField(max_length=255, null=True, blank=True)
    core_micro = models.CharField(max_length=255, null=True, blank=True)
    gbo = models.CharField(max_length=50, null=True, blank=True)
    # Verification flow
    checked_by = models.CharField(max_length=100, null=True, blank=True)
    verified_by = models.CharField(max_length=100, null=True, blank=True)
    approved_by = models.CharField(max_length=100, null=True, blank=True)

    # Submission info
    submitted_by = models.CharField(max_length=100)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report for {self.ticket.report_register_no}"


class Specpartmaster(models.Model):

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_part_names",
        blank=True,
        null=True,
    )
    part_no = models.CharField(max_length=100)
    part_name = models.CharField(max_length=255)

    surface_min = models.FloatField(null=True, blank=True)
    surface_max = models.FloatField(null=True, blank=True)

    core_min = models.FloatField(null=True, blank=True)
    core_max = models.FloatField(null=True, blank=True)

    ecd_min = models.FloatField(null=True, blank=True)
    ecd_max = models.FloatField(null=True, blank=True)

    case_micro = models.CharField(max_length=100, null=True, blank=True)
    core_micro = models.CharField(max_length=100, null=True, blank=True)

    gbo = models.CharField(max_length=100, null=True, blank=True)
    carbide = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.part_no

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "part_no"], name="unique_part_per_plant"
            )
        ]


class ProcessMaster(models.Model):
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_processes",
        blank=True,
        null=True,
    )
    process_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.process_name

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "process_name"], name="unique_process_per_plant"
            )
        ]


class VendorMaster(models.Model):
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_vendors",
        blank=True,
        null=True,
    )
    vendor_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.vendor_name

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "vendor_name"], name="unique_vendor_per_plant"
            )
        ]


class Tool(models.Model):
    """Model representing a tool."""

    tool_no = models.CharField(
        max_length=50, unique=True, null=True, blank=True
    )  # Tool Number
    tool_name = models.CharField(max_length=100, null=True, blank=True)  # Tool Name
    tool_life_count = models.PositiveIntegerField(
        null=True, blank=True
    )  # Tool Life (Count)

    STATUS_CHOICES = [
        ("Available", "Available"),
        ("In Use", "In Use"),
        ("Damaged", "Damaged"),
        ("Maintenance", "Maintenance"),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Available",
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.tool_no} - {self.tool_name}"


class ToolSet(models.Model):
    part_name = models.CharField(max_length=100)
    child_tools = models.ManyToManyField(Tool)

    def __str__(self):
        return self.part_name


class Instrument(TimeStampedModel):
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
        elif self.calibration_unit == "months":
            return base_date + relativedelta(months=self.calibration_frequency)
        elif self.calibration_unit == "years":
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
        return {
            "PASS": "green",
            "FAIL": "red",
            "SERVICE": "yellow",
            "STO": "orange",
        }.get(self.status, "gray")


class CalibrationMasterDetail(TimeStampedModel):
    calibration = models.ForeignKey(
        CalibrationRecord, on_delete=models.CASCADE, related_name="master_details_list"
    )
    detail = models.CharField(max_length=255)

    def __str__(self):
        return self.detail


class CalibrationMasterFile(TimeStampedModel):
    calibration = models.ForeignKey(
        CalibrationRecord, on_delete=models.CASCADE, related_name="master_files"
    )
    file = models.FileField(upload_to="calibration/master_files/")

    def __str__(self):
        return self.file.name


class LocationMaster(TimeStampedModel):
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


class FMEAPart(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    FREQUENCY_UNIT_CHOICES = (
        ("days", "Days"),
        ("months", "Months"),
        ("years", "Years"),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    part_no = models.CharField(max_length=100)
    part_description = models.CharField(max_length=255)
    last_review_date = models.DateField(null=True, blank=True)
    customer = models.CharField(max_length=255, null=True, blank=True)
    frequency_number = models.IntegerField(blank=True, null=True)
    frequency_unit = models.CharField(
        max_length=10, default=True, choices=FREQUENCY_UNIT_CHOICES
    )
    next_review_date = models.DateField(blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="fmea/part_images/", null=True, blank=True)
    updated_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)
    completed_cycles = models.PositiveIntegerField(default=0)
    approval_status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )

    def save(self, *args, **kwargs):
        if self.part_no:
            self.part_no = self.part_no.upper()
        if self.part_description:
            self.part_description = self.part_description.upper()
        if self.customer:
            self.customer = self.customer.upper()
        if self.comment:
            self.comment = self.comment.upper()

        if self.last_review_date and self.frequency_number and self.frequency_unit:
            if self.frequency_unit == "days":
                self.next_review_date = self.last_review_date + timedelta(
                    days=self.frequency_number
                )
            elif self.frequency_unit == "months":
                self.next_review_date = self.last_review_date + relativedelta(
                    months=self.frequency_number
                )
            elif self.frequency_unit == "years":
                self.next_review_date = self.last_review_date + relativedelta(
                    years=self.frequency_number
                )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.part_no}"


class FMEAHistory(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    APPROVAL_CHOICES = (
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    part = models.ForeignKey(FMEAPart, on_delete=models.CASCADE, related_name="history")
    review_date = models.DateField(auto_now_add=True)
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    comments = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    approval_status = models.CharField(
        max_length=10, choices=APPROVAL_CHOICES, default="pending"
    )
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_fmea",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.comments:
            self.comments = self.comments.upper()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"History for {self.part.part_no}"


class MachineMaster(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    machine_name = models.CharField(max_length=255, null=True, blank=True)
    machine_unique_id = models.CharField(max_length=200, null=True, blank=True)
    installation_date = models.DateField(null=True, blank=True)
    assigned_to = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    qr_code = models.ImageField(upload_to="qr_codes/", blank=True, null=True)
    collection_id = models.CharField(max_length=100, null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.machine_name:
            self.machine_name = self.machine_name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return str(self.id)


class MachineMasterDetail(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    master = models.ForeignKey(
        MachineMaster, related_name="details", on_delete=models.CASCADE
    )
    key = models.CharField(max_length=200)
    value = models.TextField()

    def __str__(self):
        return f"{self.key} : {self.value}"


class MachineDocument(models.Model):
    DOCUMENT_TYPES = [
        ("manual", "Machine Manual"),
        ("jh", "JH Sheet"),
        ("validation", "Mfg Validation Report"),
        ("spares", "Critical Spares List"),
        ("pm", "PM Check List"),
        ("sop", "SOPs"),
        ("photo", "Machine Photos"),
        ("video", "Machine Videos"),
    ]
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    master = models.ForeignKey(
        MachineMaster, related_name="documents", on_delete=models.CASCADE
    )
    doc_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    file = models.FileField(upload_to="machine_documents/")
    file_id = models.CharField(max_length=250, null=True, blank=True)

    def __str__(self):
        return f"{self.master} - {self.doc_type}"


class MachineFieldMaster(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class MachineServiceHistory(models.Model):

    machine = models.ForeignKey(
        MachineMaster, on_delete=models.CASCADE, related_name="service_history"
    )

    plant = models.CharField(max_length=10)
    notification = models.CharField(max_length=50)
    equipment = models.CharField(max_length=50)
    equipment_description = models.CharField(max_length=255)

    problem = models.TextField()

    work_center = models.CharField(max_length=100)

    start_date = models.CharField(max_length=20, null=True, blank=True)
    start_time = models.CharField(max_length=20, null=True, blank=True)

    end_date = models.CharField(max_length=20, null=True, blank=True)
    end_time = models.CharField(max_length=20, null=True, blank=True)

    downtime = models.CharField(max_length=20, null=True, blank=True)
    status = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.machine.machine_unique_id} - {self.notification}"


class ChecklistSubmission(models.Model):
    """Model representing a checklist submission."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="checklist_submissions",
        blank=True,
        null=True,
    )
    operator_qr = models.IntegerField()
    machine = models.ForeignKey(
        MachineMaster, on_delete=models.CASCADE, null=True, blank=True
    )

    submitted_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL
    )
    approved_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.machine.machine_unique_id} - {self.operator_qr} ({self.submitted_at})"


class ChecklistItem(models.Model):
    """Model representing an item in a checklist submission."""

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="checklist_items",
        blank=True,
        null=True,
    )
    submission = models.ForeignKey(
        ChecklistSubmission, on_delete=models.CASCADE, related_name="items"
    )
    label = models.CharField(max_length=255)
    value = models.CharField(max_length=255)
    is_na = models.BooleanField(default=False)
    image = models.ImageField(upload_to="checklist_images/", blank=True, null=True)

    def __str__(self):
        return self.label


class ChecklistTemplate(models.Model):
    """Model representing a checklist template for a machine type."""

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="checklist_templates",
        blank=True,
        null=True,
    )
    machine_type = models.CharField(max_length=50)
    label = models.CharField(max_length=255, null=True, blank=True)
    example_image = models.ImageField(
        upload_to="checklist_examples/",
        null=True,
        blank=True,
        help_text="Optional example image for operator reference",
    )

    def __str__(self):
        return f"{self.machine_type} - {self.label}"


class MenuMaster(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class PlantMenuPermission(models.Model):
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE)
    menu = models.ForeignKey(MenuMaster, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("plant", "menu")


class PlantMailConfig(models.Model):
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="mail_configs",
        blank=True,
        null=True,
    )

    menu = models.ForeignKey(
        MenuMaster,
        on_delete=models.CASCADE,
        related_name="mail_configs",
        blank=True,
        null=True,
    )

    to_emails = models.TextField(help_text="Comma separated TO emails")
    cc_emails = models.TextField(blank=True, null=True)
    bcc_emails = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("plant", "menu")

    def _clean_list(self, value):
        if not value:
            return []
        return [
            e.strip()
            for e in value.split(",")
            if e and e.strip() and e.strip().lower() != "none"
        ]

    def get_to_list(self):
        return self._clean_list(self.to_emails)

    def get_cc_list(self):
        return self._clean_list(self.cc_emails)

    def get_bcc_list(self):
        return self._clean_list(self.bcc_emails)

    def __str__(self):
        plant_name = self.plant.name if self.plant else "No Plant"
        menu_name = self.menu.name if self.menu else "No Menu"
        return f"{plant_name} - {menu_name}"
