"""Models for extra functionalities such as logging, menu permissions, and email configurations."""

from django.db import models
from django.contrib.auth import get_user_model

from Accounts.models import Plant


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
        """Helper method to clean and split comma-separated email lists."""
        if not value:
            return []
        return [
            e.strip()
            for e in value.split(",")
            if e and e.strip() and e.strip().lower() != "none"
        ]

    def get_to_list(self):
        """Return cleaned list of TO emails."""
        return self._clean_list(self.to_emails)

    def get_cc_list(self):
        """Return cleaned list of CC emails."""
        return self._clean_list(self.cc_emails)

    def get_bcc_list(self):
        """Return cleaned list of BCC emails."""

        return self._clean_list(self.bcc_emails)

    def __str__(self):
        plant_name = self.plant.name if self.plant else "No Plant"
        menu_name = self.menu.name if self.menu else "No Menu"
        return f"{plant_name} - {menu_name}"
