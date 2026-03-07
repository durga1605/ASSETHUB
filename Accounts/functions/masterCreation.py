"""masterCreation"""

from __future__ import annotations

import traceback
from typing import Any, Mapping

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from Core.utils import createLog

from ..models import (
    Department,
    Designation,
    Division,
    Employee,
    Grade,
    Plant,
    Role,
    Section,
)

User = get_user_model()

API_TIMEOUT: int = getattr(settings, "WELCOMEAPI_TIMEOUT", 10)
WELCOME_API_URL: str = settings.WELCOMEAPI

# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------


def _get_or_create_model_instance(model, code: str | None, name: str | None):
    """Return existing model row for the given code or create a new one."""
    if not code:
        return None

    instance = model.objects.filter(code=code).first()
    return instance or model.objects.create(code=code, name=(name or "").upper())


def create_plant(code: str | None, name: str | None):
    """Create or get a Plant instance for the given code and name."""
    return _get_or_create_model_instance(Plant, code, name)


def create_department(code: str | None, name: str | None):
    """Create or get a Department instance for the given code and name."""
    return _get_or_create_model_instance(Department, code, name)


def create_division(code: str | None, name: str | None):
    """Create or get a Division instance for the given code and name"""
    return _get_or_create_model_instance(Division, code, name)


def create_designation(code: str | None, name: str | None):
    """Create or get a Designation instance for the given code and name."""
    return _get_or_create_model_instance(Designation, code, name)


def create_grade(code: str | None, name: str | None):
    """Create or get a Grade instance for the given code and name."""
    return _get_or_create_model_instance(Grade, code, name)


def create_section(code: str | None, name: str | None):
    """Create or get a Section instance for the given code and name."""
    return _get_or_create_model_instance(Section, code, name)


# ---------------------------------------------------------------------------
# Welcome REST API helpers
# ---------------------------------------------------------------------------


def _request_welcome_api(
    payload: Mapping[str, Any], *, token: str | None = None
) -> Mapping[str, Any]:
    """Perform a POST request to the Welcome API with sane defaults."""
    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.post(
        WELCOME_API_URL,
        json=payload,
        headers=headers,
        timeout=API_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def _get_welcome_api_token() -> str:
    """
    Fetch an access token from the Welcome API.

    Returns
    -------
    str
        The access token string.
    """
    token_data = _request_welcome_api({"apitype": "accesstoken"})
    return token_data["token"]


def fetch_employee_data(emp_id: str) -> Mapping[str, Any]:
    """Return the raw Welcome JSON blob for the given employee ID."""
    token = _get_welcome_api_token()
    return _request_welcome_api({"apitype": "details", "username": emp_id}, token=token)


# ---------------------------------------------------------------------------
# Public API – Employee bootstrap
# ---------------------------------------------------------------------------


# pylint: disable=R0801
def get_or_create_user(request, username: str, role_id: int) -> Employee | None:
    """Resolve username to an Employee instance, creating it if necessary."""
    try:
        # Short‑circuit if everything already exists ---------------------------
        existing_dj_user = User.objects.filter(username=username).first()
        if existing_dj_user:
            employee = Employee.objects.filter(employee_code=existing_dj_user).first()
            if employee:
                return employee

        # Retrieve remote metadata -------------------------------------------
        data = fetch_employee_data(username)

        # Master data rows ----------------------------------------------------
        plant = create_plant(data.get("location_code"), data.get("locationname"))
        department = create_department(
            data.get("department_code"), data.get("departmentname")
        )
        division = create_division(data.get("division_code"), data.get("division_name"))
        designation = create_designation(
            data.get("designation_code"), data.get("designationname")
        )
        grade = create_grade(data.get("grade_code"), data.get("grade_name"))
        section = create_section(data.get("section_code"), data.get("section_name"))

        # Core auth user ------------------------------------------------------
        dj_user = User.objects.create_user(
            username=username,
            first_name=data.get("employeename", "")[:30],
            password=None,  # unusable
        )

        # Business‑layer user (Employee) --------------------------------------
        employee = Employee.objects.create(
            employee_code=dj_user,
            employee_name=data.get("employeename"),
            role=Role.objects.get(role_id=role_id),
            plant=plant,
            department=department,
            division=division,
            designation=designation,
            grade=grade,
            section=section,
            gender=data.get("gender") or None,
            mobile=data.get("mobile") or None,
            dob=_parse_date_safe(data.get("employee_dob")),
            doj=_parse_date_safe(data.get("employee_doj")),
        )

        createLog.CreateLog(
            request,
            0,
            (
                f"{employee.employee_code.username} "
                f"({employee.employee_name}) created as role {role_id}"
            ),
        )
        return employee

    except requests.RequestException as exc:  # Networking or HTTP errors
        createLog.CreateLog(request, 2, f"Welcome API error for {username}: {exc}")

    except Exception:  # pragma: no cover – unexpected runtime error
        createLog.CreateLog(request, 2, traceback.format_exc())

    return None


def _parse_date_safe(value: str | None):
    """Convert a string value (YYYY-MM-DD) to a datetime.date or None."""
    if not value:
        return None
    return timezone.datetime.strptime(value, "%Y-%m-%d").date()
