"""Models for FMEA (Failure Mode and Effects Analysis) parts and their review history."""

from datetime import timedelta
import uuid
from dateutil.relativedelta import relativedelta
from django.db import models
from django.contrib.auth import get_user_model
from Accounts.models import Plant

User = get_user_model()


class FMEAPart(models.Model):
    """Model representing a part that is subject to FMEA (Failure Mode and Effects Analysis)."""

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
    """Model representing the history of reviews for a part under FMEA analysis."""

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
