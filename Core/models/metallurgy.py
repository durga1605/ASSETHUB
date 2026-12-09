"""Models for metallurgy ticketing system, including  master data."""

import uuid

from django.db import models
from django.utils import timezone

from Accounts.models import Division, Plant


def generate_report_no():
    """Generate the next unique report register number for MetallurgyTicket."""
    last = MetallurgyTicket.objects.order_by("id").last()
    if not last:
        return "OS-E-01"
    last_no = int(last.report_register_no.split("-")[-1])
    return f"OS-E-{str(last_no + 1).zfill(2)}"


def generate_instrument_id():
    """Generate a unique UUID for instrument ID."""
    return str(uuid.uuid4())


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
    VENDOR_TYPE_CHOICES = (
        ("inhouse", "Inhouse"),
        ("vendor", "Vendor"),
    )
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_tickets",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)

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
    vendor_type = models.CharField(
        max_length=10,
        choices=VENDOR_TYPE_CHOICES,
        default="inhouse",
    )
    vendor_details = models.CharField(max_length=100)
    batch_number = models.CharField(max_length=50)
    batch_qty = models.IntegerField()
    batch_qty_scale = models.CharField(
        max_length=5, choices=BATCH_QTY_CHOICE, default="Kg's"
    )
    material_grade = models.CharField(max_length=100, null=True)
    customer_email = models.EmailField(null=True)
    result = models.CharField(max_length=55, default="OK")
    inspected_by = models.CharField(max_length=100)
    # inspected_date = models.DateField(default=timezone.now)
    verified_by = models.CharField(max_length=100, null=True)
    approved_by = models.CharField(max_length=100, null=True)
    report_pdf = models.FileField(upload_to="met_reports/", null=True)
    remarks = models.TextField(null=True)
    sheet_json = models.JSONField(null=True)
    reference_no = models.CharField(max_length=50, null=True)
    qr_generated = models.BooleanField(default=False)
    qr_code_image = models.ImageField(upload_to="qr_codes/", null=True)
    spec_surface_min = models.CharField(max_length=100, null=True)
    spec_surface_max = models.CharField(max_length=100, null=True)
    spec_surface_scale = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    spec_core_min = models.CharField(max_length=100, null=True)
    spec_core_max = models.CharField(max_length=100, null=True)
    spec_core_scale = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    spec_casedepth_min = models.CharField(max_length=100, null=True)
    spec_casedepth_max = models.CharField(max_length=100, null=True)
    spec_casedepth_scale = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    case_micro_spec = models.CharField(max_length=100, null=True)
    core_micro_spec = models.CharField(max_length=100, null=True)
    spec_gbo = models.CharField(max_length=100, null=True)
    spec_carbide = models.CharField(max_length=100, null=True)
    customer_name = models.CharField(max_length=255, null=True)
    customer_part_no = models.CharField(max_length=255, null=True)
    inspection_stage = models.CharField(max_length=200, null=True)
    part_drawing = models.FileField(upload_to="part_drawings/", null=True)
    cut_off = models.CharField(max_length=100, null=True)
    mail_id = models.EmailField(null=True, blank=True)
    ticket_created_by = models.CharField(max_length=150, null=True, blank=True)
    ticket_created_at = models.DateTimeField(
        default=timezone.now, editable=False, blank=True, null=True
    )
    dimensional_specs = models.JSONField(default=dict, blank=True)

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
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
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
    micro_photo_case = models.ImageField(upload_to="metallurgy/photos/", null=True)
    micro_photo_core = models.ImageField(upload_to="metallurgy/photos/", null=True)
    micro_other = models.ImageField(upload_to="metallurgy/photos/", null=True)
    micro_nmtp = models.ImageField(upload_to="metallurgy/photos", null=True)

    observation_table = models.JSONField(null=True)

    # Final Judgement
    disposition = models.CharField(
        max_length=20,
        choices=[
            ("Accepted", "Accepted"),
            ("Rejected", "Rejected"),
        ],
    )
    remarks = models.TextField(null=True)
    cut_off_value = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=500,
        help_text="Cut off value for case depth graph",
    )
    instruments_used = models.JSONField(
        default=list, help_text="List of instruments used during inspection"
    )
    case_micro = models.CharField(max_length=255, null=True)
    core_micro = models.CharField(max_length=255, null=True)
    gbo = models.CharField(max_length=50, null=True)
    carbide_micro = models.CharField(max_length=50, null=True)
    # Verification flow
    checked_by = models.CharField(max_length=100, null=True)
    verified_by = models.CharField(max_length=100, null=True)
    approved_by = models.CharField(max_length=100, null=True)
    micro_case_magnification = models.CharField(
        max_length=20,
        null=True,
    )

    micro_core_magnification = models.CharField(
        max_length=20,
        null=True,
    )

    micro_gbo_magnification = models.CharField(
        max_length=20,
        null=True,
    )

    micro_carbide_magnification = models.CharField(
        max_length=20,
        null=True,
    )
    # Submission info
    submitted_by = models.CharField(max_length=100)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Report for {self.ticket.report_register_no}"


class MetallurgyNotification(models.Model):
    """Track idempotent email attempts for report workflow events."""

    TYPE_REJECTION = "REJECTION"
    TYPE_SUBMISSION_PDF = "SUBMISSION_PDF"
    TYPE_ACCEPTED_PDF = "ACCEPTED_PDF"
    TYPE_CHOICES = (
        (TYPE_REJECTION, "Rejection"),
        (TYPE_SUBMISSION_PDF, "Submission PDF"),
        (TYPE_ACCEPTED_PDF, "Accepted PDF"),
    )
    STATUS_PENDING = "PENDING"
    STATUS_PROCESSING = "PROCESSING"
    STATUS_SENT = "SENT"
    STATUS_FAILED = "FAILED"
    STATUS_CHOICES = (
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_SENT, "Accepted by mail service"),
        (STATUS_FAILED, "Failed"),
    )

    report = models.ForeignKey(
        MetallurgyReport,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    event_id = models.UUIDField()
    notification_type = models.CharField(max_length=24, choices=TYPE_CHOICES)
    recipient_email = models.EmailField(blank=True)
    report_link = models.URLField(blank=True)
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    attempt_count = models.PositiveIntegerField(default=0)
    retryable = models.BooleanField(default=True)
    last_error = models.TextField(blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("report", "event_id", "notification_type"),
                name="unique_metallurgy_notification_event",
            )
        ]
        ordering = ("created_at",)

    def __str__(self):
        return f"{self.notification_type} for {self.report_id} ({self.status})"


class Specpartmaster(models.Model):
    """Model representing a specification for a part in metallurgy."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_part_names",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    part_no = models.CharField(max_length=100)
    part_name = models.CharField(max_length=255)
    surface_min = models.FloatField(null=True)
    surface_max = models.FloatField(null=True)
    core_min = models.FloatField(null=True)
    core_max = models.FloatField(null=True)
    ecd_min = models.FloatField(null=True)
    ecd_max = models.FloatField(null=True)
    pcd_min = models.FloatField(null=True, blank=True)
    pcd_max = models.FloatField(null=True, blank=True)
    rcd_min = models.FloatField(null=True, blank=True)
    rcd_max = models.FloatField(null=True, blank=True)
    id_min = models.FloatField(null=True, blank=True)
    id_max = models.FloatField(null=True, blank=True)
    od_min = models.FloatField(null=True, blank=True)
    od_max = models.FloatField(null=True, blank=True)
    case_micro = models.CharField(max_length=100, null=True)
    core_micro = models.CharField(max_length=100, null=True)
    gbo = models.CharField(max_length=100, null=True)
    carbide = models.CharField(max_length=100, null=True)
    customer_name = models.CharField(max_length=255, null=True)
    customer_part_no = models.CharField(max_length=255, null=True)
    image = models.ImageField(upload_to="part_images/", null=True)
    mat_grade = models.CharField(max_length=100, null=True)
    surface_scale = models.CharField(max_length=10, null=True)
    core_scale = models.CharField(max_length=10, null=True)
    ecd_scale = models.CharField(max_length=10, null=True)
    cut_off = models.CharField(max_length=100, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    part_emails = models.JSONField(
        null=True, blank=True, help_text="List of emails ending with .lgb.co.in"
    )
    dimensional_specs = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.part_no

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "part_no", "customer_part_no"],
                name="unique_part_per_plant",
            )
        ]


class ProcessMaster(models.Model):
    """Model representing a process in metallurgy."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_processes",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)

    process_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.process_name

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "process_name"],
                name="unique_process_per_plant",
            )
        ]


class VendorMaster(models.Model):
    """Model representing a vendor in metallurgy."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_vendors",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    vendor_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.vendor_name

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "vendor_name"],
                name="unique_vendor_per_plant",
            )
        ]


class InhouseMaster(models.Model):
    """
    Model representing an in-house location master for metallurgy ticket management.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_inhouse_locations",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    inhouse_name = models.CharField(
        max_length=255,
        help_text="Name of the in-house location or plant internal area.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the in-house name as string representation."""
        return self.inhouse_name

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "inhouse_name"],
                name="unique_inhouse_location_per_plant",
            )
        ]
        verbose_name = "In-house Location"
        verbose_name_plural = "In-house Locations"


class MetallurgyUserMaster(models.Model):
    """Master table for employees who can verify/approve metallurgy reports."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_user_masters",
        null=True,
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    employee_no = models.CharField(max_length=50)
    employee_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return employee number and name for display."""
        return f"{self.employee_no} - {self.employee_name}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "employee_no"],
                name="unique_metallurgy_employee_per_plant",
            )
        ]


class MetallurgyInstrument(models.Model):
    """Model representing instrument details used in metallurgy."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_instruments",
        null=True,
    )

    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )

    instrument_id = models.CharField(
        max_length=100,
        default=generate_instrument_id,
    )

    description = models.CharField(max_length=255)

    make_model = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["plant", "division", "instrument_id"],
                name="unique_metallurgy_instrument_per_plant",
            )
        ]

    def __str__(self):
        return f"{self.instrument_id} - {self.description}"


class ScaleMaster(models.Model):
    """Model representing hardness/ECD scales used in metallurgy."""

    SCALE_TYPES = (
        ("SURFACE", "Surface"),
        ("CORE", "Core"),
        ("ECD", "ECD"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="metallurgy_scales",
        null=True,
    )

    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        null=True,
    )

    scale_name = models.CharField(
        max_length=50,
        null=True,
    )

    scale_type = models.CharField(
        max_length=20,
        choices=SCALE_TYPES,
        null=True,
    )

    is_active = models.BooleanField(
        default=True,
        null=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "metallurgy_scale_master"
        ordering = ["scale_type", "scale_name"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "plant",
                    "division",
                    "scale_name",
                    "scale_type",
                ],
                name="unique_scale_per_plant_division",
            )
        ]

    def __str__(self):
        return f"{self.scale_name} ({self.scale_type})"
