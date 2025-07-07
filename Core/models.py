"""Core app models for assets, services, machines, and calibration."""

import uuid
from datetime import date
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from django.utils import timezone

User = get_user_model()


class AssetLogs(models.Model):
    """Represents logs for the Asset Management System."""

    timestamp = models.DateTimeField(auto_now_add=True, editable=False)
    ip = models.GenericIPAddressField(editable=False)
    user = models.ForeignKey(
        User, on_delete=models.DO_NOTHING, editable=False, null=True
    )
    path = models.URLField(null=True)
    level = models.CharField(max_length=2, editable=False)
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
    """Model representing an asset."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    machine_id = models.CharField(max_length=100, unique=True)

    machine_type = models.CharField(max_length=100)
    install_date = models.DateField()
    maint_date = models.DateField()
    maintenance_date = models.DateField(null=True, blank=True)
    min_power = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    max_power = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.machine_id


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
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    service_started = models.BooleanField(default=False)
    service_number = models.CharField(
        max_length=100, unique=True, blank=False, default="SR-0000"
    )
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
        current = now()
        durations = {"created": None, "in_progress": None, "completed": None}

        def format_duration(delta):
            if not delta:
                return None
            total_minutes = delta.total_seconds() / 60
            if total_minutes < 1:
                return "less than a minute"
            elif total_minutes < 60:
                return f"{int(total_minutes)} minute(s)"
            elif total_minutes < 1440:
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
        if self.status.lower() == "in progress" and not self.in_progress_at:
            self.in_progress_at = now()

        if self.status.lower() == "completed":
            if not self.completed_at:
                self.completed_at = now()
            if not self.completed_date:
                self.completed_date = now().date()
        super().save(*args, **kwargs)

    def mark_in_progress(self):
        if self.status == "Created":
            self.status = "In Progress"
            if not self.in_progress_at:
                self.in_progress_at = timezone.now()
            self.save(update_fields=["status", "in_progress_at"])

    def __str__(self):
        return f"Image  uploaded on {self.uploaded_at}"


class ServiceTask(models.Model):
    """Model representing a service task."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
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


class ChecklistSubmission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    operator_qr = models.CharField(max_length=100)
    machine = models.ForeignKey(Asset, on_delete=models.CASCADE)
    submitted_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL
    )
    approved_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.machine.machine_id} - {self.operator_qr} ({self.submitted_at})"


class ChecklistItem(models.Model):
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
    machine_type = models.CharField(max_length=100)
    label = models.CharField(max_length=255, null=True, blank=True)
    example_image = models.ImageField(
        upload_to="checklist_examples/",
        null=True,
        blank=True,
        help_text="Optional example image for operator reference",
    )

    def __str__(self):
        return f"{self.machine_type} - {self.label}"
