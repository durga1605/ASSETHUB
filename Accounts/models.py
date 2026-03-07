"""This module defines the database models for the Accounts application."""

import uuid
from django.db import models
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.contrib.auth import get_user_model


User = get_user_model()


class Role(models.Model):
    """Represents a user role in the system."""

    role_id = models.CharField(max_length=3, primary_key=True)
    role_name = models.CharField(max_length=25)

    class Meta:
        verbose_name = "Role"
        verbose_name_plural = "Roles"

    def __str__(self):
        return f"{self.role_name}"


class Plant(models.Model):
    """Represents a plant in the organization"""

    code = models.CharField(max_length=3, primary_key=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        """Return the string representation of the plant, including name and code."""
        return f"{self.name}  ({self.code})"


class Department(models.Model):
    """Represents a department in the organization"""

    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        return f"{self.name}  ({self.code})"


class Division(models.Model):
    """Represents a division in the organization."""

    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        return self.name


class Designation(models.Model):
    """Represents a designation in the organization."""

    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        return self.name


class Grade(models.Model):
    """Represents a grade in the organization."""

    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        return self.name


class Cadre(models.Model):
    """Represents a cadre in the organization."""

    name = models.CharField(max_length=1, unique=True)
    name = models.CharField(max_length=50, unique=False)

    def __str__(self):
        return self.name


class Section(models.Model):
    """Represents a section in the organization."""

    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=40, unique=False)

    def __str__(self):
        return self.name


class Employee(models.Model):
    """Represents an employee in the organization."""

    employee_id = models.UUIDField(
        default=uuid.uuid4, editable=False, primary_key=True, unique=True
    )
    employee_code = models.ForeignKey(User, on_delete=models.CASCADE)
    employee_name = models.CharField(max_length=35)
    plant = models.ForeignKey(Plant, on_delete=models.CASCADE, related_name="emp_plant")
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="emp_department"
    )
    division = models.ForeignKey(Division, on_delete=models.CASCADE, null=True)
    designation = models.ForeignKey(Designation, on_delete=models.CASCADE)
    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, null=True)
    cadre = models.ForeignKey(Cadre, on_delete=models.CASCADE, null=True)
    section = models.ForeignKey(Section, on_delete=models.CASCADE, null=True)
    role = models.ForeignKey(Role, on_delete=models.DO_NOTHING, default=1)
    gender = models.CharField(max_length=8, null=True)
    mobile = models.CharField(max_length=10, null=True)
    email = models.EmailField(null=True)
    dob = models.DateField(null=True, auto_now_add=False, auto_now=False)
    doj = models.DateField(null=True, auto_now_add=False, auto_now=False)
    last_seen = models.DateTimeField(null=True)
    plant_access = models.ManyToManyField(Plant, related_name="accessed_users")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    all_plant_access = models.BooleanField(default=False)

    def __str__(self):
        """Return the string representation of the employee, which is the employee's name."""
        return self.employee_name

    def Last_login(self):
        """Get the last login time of the employee's user account."""

        return User.objects.get(username=self.employee_code).last_login

    def is_live(self):
        """Check if the employee is considered 'live' (active within the last 10 minutes)."""
        if self.last_seen:
            now = timezone.now()
            time_difference = now - self.last_seen
            return time_difference.total_seconds() <= 10 * 60
        return False

    def is_active(self):
        """Check if the employee has an active session."""
        active_sessions = Session.objects.filter(expire_date__gte=timezone.now())
        for session in active_sessions:
            session_data = session.get_decoded()
            if (
                "_auth_user_id" in session_data
                and int(session_data["_auth_user_id"]) == self.employee_code.pk
            ):
                return True
        return False

    class Meta:
        indexes = [
            models.Index(fields=["employee_id"]),
            models.Index(fields=["employee_code"]),
        ]


class SapPlant(models.Model):
    """Represents a SAP plant with a unique code and associated plant details."""

    code = models.CharField(max_length=4, primary_key=True)
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="sap_plants",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=40)

    def __str__(self):
        """Return a string representation of the SAP plant code."""
        return f"{self.code}"
