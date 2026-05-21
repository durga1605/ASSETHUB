"""Views for metallurgy ticket management."""

from django.db.models import Q

from Accounts.models import Division, Plant

from ...models.metallurgy import (
    MetallurgyUserMaster,
)

DIVISION_WISE_PLANT_CODE = "123"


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
            if user_role in ["2", "4b"]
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
