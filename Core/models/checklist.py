"""Models for checklist submissions, checklist items, and checklist templates."""

import uuid

from django.db import models
from django.contrib.auth import get_user_model

from Accounts.models import Plant
from Core.models.asset import MachineMaster

User = get_user_model()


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
