"""
Models for asset management, including Asset, AssetDetail, MachineFile, MachineMaster,
"""

import uuid
from io import BytesIO
import qrcode
from django.utils import timezone
from django.db import models
from django.urls import reverse
from django.core.files import File
from Accounts.models import Plant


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
    """Model representing key-value details for an asset."""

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
    """Model representing a file associated with an asset (machine)."""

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


class MachineMaster(models.Model):
    """Model representing the master record for a machine."""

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
    """Model representing a key-value detail for a machine master record."""

    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    master = models.ForeignKey(
        MachineMaster, related_name="details", on_delete=models.CASCADE
    )
    key = models.CharField(max_length=200)
    value = models.TextField()

    def __str__(self):
        return f"{self.key} : {self.value}"


class MachineDocument(models.Model):
    """Model representing a document associated with a machine master record."""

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
    """Model representing a master record for machine fields that can be used in service history."""

    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, blank=True, null=True)
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class MachineServiceHistory(models.Model):
    """Model representing a service history record for a machine."""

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
