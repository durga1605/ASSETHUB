"""Models for extra functionalities such as logging, menu permissions, and email configurations."""

import json

from django.contrib.auth import get_user_model
from django.db import models

from Accounts.models import Division, Plant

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


class MenuMaster(models.Model):
    """Model representing a menu item in the application."""

    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class PlantMenuPermission(models.Model):
    """Model representing the permission of a plant to access a specific menu item."""

    plant = models.ForeignKey(Plant, on_delete=models.CASCADE)
    menu = models.ForeignKey(MenuMaster, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("plant", "menu")


class PlantMailConfig(models.Model):
    """Model representing the email configuration for a plant and menu combination."""

    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="mail_configs",
        null=True,
    )

    menu = models.ForeignKey(
        MenuMaster,
        on_delete=models.CASCADE,
        related_name="mail_configs",
        null=True,
    )
    division = models.ForeignKey(
        Division,
        on_delete=models.CASCADE,
        related_name="mail_configs",
        null=True,
        blank=True,
    )

    to_emails = models.TextField(help_text="Comma separated TO emails")
    cc_emails = models.TextField(null=True)
    bcc_emails = models.TextField(null=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("plant", "menu")

    def _load_json_map(self, value):
        """Parse division-wise JSON map if stored in text field."""
        if not value:
            return None
        try:
            data = json.loads(value)
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        cleaned = {}
        for key, raw_list in data.items():
            if not isinstance(raw_list, list):
                continue
            cleaned[str(key)] = [
                str(item).strip() for item in raw_list if str(item).strip()
            ]
        return cleaned

    def _clean_list(self, value):
        """Helper method to clean and split comma-separated email lists."""
        json_map = self._load_json_map(value)
        if json_map is not None:
            merged = set()
            for emails in json_map.values():
                merged.update(emails)
            return sorted(merged)
        if not value:
            return []
        return [
            e.strip()
            for e in value.split(",")
            if e and e.strip() and e.strip().lower() != "none"
        ]

    def _division_list(self, value, division_code):
        """Return email list for selected division."""
        json_map = self._load_json_map(value)
        if json_map is None:
            return self._clean_list(value)
        return json_map.get(str(division_code), [])

    def set_division_emails(self, field_name, division_code, emails):
        """Store one division list in JSON map format."""
        current = getattr(self, field_name) or ""
        json_map = self._load_json_map(current)
        if json_map is None:
            json_map = {}
        json_map[str(division_code)] = [
            email.strip() for email in (emails or []) if email and email.strip()
        ]
        setattr(self, field_name, json.dumps(json_map))

    def get_to_list(self):
        """Return cleaned list of TO emails."""
        return self._clean_list(self.to_emails)

    def get_cc_list(self):
        """Return cleaned list of CC emails."""
        return self._clean_list(self.cc_emails)

    def get_bcc_list(self):
        """Return cleaned list of BCC emails."""

        return self._clean_list(self.bcc_emails)

    def get_division_to_list(self, division_code):
        """Return division TO list."""
        return self._division_list(self.to_emails, division_code)

    def get_division_cc_list(self, division_code):
        """Return division CC list."""
        return self._division_list(self.cc_emails, division_code)

    def get_division_bcc_list(self, division_code):
        """Return division BCC list."""
        return self._division_list(self.bcc_emails, division_code)

    def __str__(self):
        plant_name = self.plant.name if self.plant else "No Plant"
        menu_name = self.menu.name if self.menu else "No Menu"
        division_name = self.division.code if self.division else "ALL"
        return f"{plant_name} - {menu_name} - {division_name}"


class PlantReportPrefix(models.Model):
    """Stores metallurgy report prefix for each plant."""

    plant = models.OneToOneField(
        Plant,
        on_delete=models.CASCADE,
        related_name="report_prefix",
    )

    prefix = models.CharField(
        max_length=20,
        unique=True,
        help_text="Example: GD, FHTD, HTD",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "plant_report_prefix"
        ordering = ["plant__name"]
        verbose_name = "Plant Report Prefix"
        verbose_name_plural = "Plant Report Prefixes"

    def __str__(self):
        return f"{self.plant.name} - {self.prefix}"
