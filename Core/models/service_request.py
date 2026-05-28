"""Models for service request management, including  and ServiceTaskImage."""

import uuid
from django.db import models
from django.utils.timezone import now
from django.contrib.auth import get_user_model
from Accounts.models import Plant

User = get_user_model()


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
        null=True,
    )
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_started = models.BooleanField(default=False)
    service_number = models.CharField(max_length=100, default="SR-0000")
    machine_id = models.CharField(max_length=100, default="UNKNOWN")
    machine_name = models.CharField(max_length=255)
    error_date = models.DateTimeField(null=True)
    requested_date = models.DateTimeField(null=True)
    schedule_date = models.DateTimeField(null=True)
    completed_date = models.DateField(null=True)
    machine_status = models.CharField(max_length=50, null=True)
    comments = models.TextField(null=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    image = models.ImageField(upload_to="service_request_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    duration = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    in_progress_at = models.DateTimeField(null=True)
    completed_at = models.DateTimeField(null=True)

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

    SERVICE_TYPE_CHOICES = [
        ("Electrical", "Electrical"),
        ("Mechanical", "Mechanical"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="service_task",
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
    service_type_details = models.CharField(
        max_length=20, choices=SERVICE_TYPE_CHOICES, null=True, blank=True
    )
    completed_by_name = models.CharField(max_length=150, null=True, blank=True)
    tool_spare = models.ForeignKey(
        "ServiceToolSpareMaster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="service_tasks",
    )
    # technician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    comments = models.TextField(null=True)
    description = models.TextField(null=True)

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
        null=True,
    )
    service_task = models.ForeignKey(
        "ServiceTask", related_name="images", on_delete=models.CASCADE
    )
    image = models.ImageField(upload_to="service_task_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for task {self.service_task.id} uploaded on {self.uploaded_at}"


class ServiceToolSpareMaster(models.Model):
    """Plant-wise master for service request tools and spare details."""

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="service_tool_spare_master",
        null=True,
    )
    tool_name = models.CharField(max_length=150)
    spare_details = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "tool_name"],
                name="unique_service_tool_per_plant",
            )
        ]
        ordering = ["tool_name"]

    def __str__(self):
        plant_code = self.plant.code if self.plant else "NA"
        return f"{self.tool_name} ({plant_code})"
