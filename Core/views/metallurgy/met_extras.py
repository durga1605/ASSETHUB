"""Views for metallurgy ticket management."""

from django.db.models import Q

from Accounts.models import Division, Employee, Plant

from ...models.metallurgy import (
    MetallurgyUserMaster,
)

DIVISION_WISE_PLANT_CODE = ("123")
REPORT_WORKFLOW_KEY = "_workflow"
REPORT_WORKFLOW_STATUSES = frozenset(
    {
        "CREATED",
        "SUBMITTED",
        "REJECTED",
        "RESUBMITTED",
        "VERIFIED",
        "APPROVED",
    }
)
METALLURGY_TICKET_ACTION_ROLES = frozenset(
    {"metallury approver", "metallury verifier","admin"}
)


def get_report_workflow(report):
    """Return workflow metadata stored alongside the report observation data."""
    observation_table = report.observation_table or {}
    workflow = observation_table.get(REPORT_WORKFLOW_KEY, {})
    if not isinstance(workflow, dict):
        workflow = {}
    history = workflow.get("history", [])
    if not isinstance(history, list):
        history = []
    if getattr(report, "disposition", None) == "Rejected":
        default_status = "REJECTED"
    elif getattr(report, "approved_by", None):
        default_status = "APPROVED"
    elif getattr(report, "verified_by", None):
        default_status = "VERIFIED"
    else:
        default_status = "SUBMITTED"
    status = workflow.get("status") or default_status
    if status == "ACCEPTED":
        status = "APPROVED" if getattr(report, "approved_by", None) else "VERIFIED"
    elif status == "CORRECTION_PENDING":
        status = "REJECTED"
    return {
        **workflow,
        "status": status,
        "history": history,
    }


def record_report_workflow_event(report, status, event):
    """Append an immutable workflow event without changing observation values."""
    observation_table = dict(report.observation_table or {})
    workflow = get_report_workflow(report)
    event = dict(event)
    event.setdefault("previous_status", workflow["status"])
    event.setdefault("new_status", status)
    workflow["status"] = status
    workflow["history"] = [*workflow["history"], event]
    if status == "REJECTED" and event.get("reason"):
        workflow["latest_rejection_reason"] = event.get("reason", "")
    elif status != "REJECTED":
        workflow.pop("latest_rejection_reason", None)
    observation_table[REPORT_WORKFLOW_KEY] = workflow
    report.observation_table = observation_table


def employee_has_metallurgy_role(employee, *role_terms):
    """Check the employee's configured role name instead of assuming role IDs."""
    role_name = (
        getattr(getattr(employee, "role", None), "role_name", "") or ""
    ).strip().casefold()
    if "metallury" not in role_name and "metallurgy" not in role_name:
        return False
    return any(term in role_name for term in role_terms)


def employee_can_verify_metallurgy(employee):
    return employee_has_metallurgy_role(employee, "verifier")


def employee_can_approve_metallurgy(employee):
    return employee_has_metallurgy_role(employee, "approver")


def employee_can_operate_metallurgy(employee):
    role = getattr(employee, "role", None)
    role_name = (getattr(role, "role_name", None) or "").strip()
    if role_name:
        return employee_has_metallurgy_role(employee, "operator")
    return getattr(role, "role_id", None) == "2"


def employee_is_metallurgy_admin(employee):
    role = getattr(employee, "role", None)
    role_name = (getattr(role, "role_name", None) or "").strip().casefold()
    return "admin" in role_name or getattr(role, "role_id", None) == "1"


def employee_can_correct_report(employee, report):
    return bool(
        report.submitted_by
        and report.submitted_by == employee.employee_code.get_username()
    )


def employee_in_ticket_scope(request, employee, ticket, allow_unassigned_division=False):
    """Match the current employee's plant/division selection to a ticket."""
    if employee_is_metallurgy_admin(employee):
        return True
    plant_obj, plant_code, division_obj = get_scope(
        request, employee, employee.role.role_id
    )
    if not plant_obj or ticket.plant_id != plant_obj.pk:
        return False
    if plant_code == DIVISION_WISE_PLANT_CODE:
        return bool(
            division_obj
            and (
                ticket.division_id == division_obj.pk
                or (allow_unassigned_division and ticket.division_id is None)
            )
        )
    return True


def can_manage_metallurgy_tickets(employee):
    """Return whether an employee may edit or delete metallurgy tickets."""
    role = getattr(employee, "role", None)

    role_name = (getattr(role, "role_name", None) or "").strip().casefold()
    return role_name in METALLURGY_TICKET_ACTION_ROLES


def get_scope(request, employee, user_role):
    """Match instrument_master plant/division scope behavior."""
    selected_plant = request.session.get("selected_plant")
    if user_role in ["2", "4b"]:
        if not selected_plant:
            return None, None, None
        plant_obj = Plant.objects.get(code=selected_plant)
        plant_code = selected_plant
    else:
        plant_obj = employee.plant
        plant_code = employee.plant.code

    division_obj = None
    if plant_code == DIVISION_WISE_PLANT_CODE:
        division_code = (
            request.session.get("selected_division")
            if user_role in ["2", "4b",]
            else (employee.division.code if employee.division else None)
        )
        if division_code:
            division_obj = Division.objects.filter(code=division_code).first()
        if not division_obj:
            return plant_obj, plant_code, None

    return plant_obj, plant_code, division_obj


def build_filter(plant_obj, plant_code, division_obj):
    """Build filter dict for models based on plant/division scope."""
    model_filter = {"plant": plant_obj}
    if plant_code == DIVISION_WISE_PLANT_CODE and division_obj:
        model_filter["division"] = division_obj
    return model_filter


def build_filter_from_ticket(ticket):
    """Same plant (+ division for 123) rules as build_filter, from ticket row."""
    if not ticket or not ticket.plant:
        return {}
    return build_filter(ticket.plant, ticket.plant.code, ticket.division)


def approval_users_qs_for_ticket(ticket):
    """Active approval users for ticket plant only (division-aware for plant 123)."""
    if not ticket or not ticket.plant_id:
        return MetallurgyUserMaster.objects.none()

    qs = MetallurgyUserMaster.objects.filter(
        plant_id=ticket.plant_id,
        is_active=True,
    )

    if ticket.plant.code == DIVISION_WISE_PLANT_CODE:
        if ticket.division_id:
            qs = qs.filter(Q(division_id=ticket.division_id) | Q(division__isnull=True))
        else:
            qs = qs.filter(division__isnull=True)

    return qs.order_by("employee_no")
