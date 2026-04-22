"""Models for metallurgy ticketing system, including  master data."""

from django.utils import timezone
from django.db import models
from Accounts.models import Plant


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
            ("Accepted", "Accepted"),
            ("Rejected", "Rejected"),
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
    """Model representing a specification for a part in metallurgy."""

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
    """Model representing a process in metallurgy."""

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
    """Model representing a vendor in metallurgy."""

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
