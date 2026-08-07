"""Scale Master"""

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Division, Employee, Plant
from Core.models.extra import AssetLogs
from Core.models.metallurgy import ScaleMaster

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def scale_master(request):
    """Scale Master"""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------------- Plant ----------------
        if user_role in ["2", "4b"]:

            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant

        else:

            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------------- Division ----------------
        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        scale_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            scale_filter["division__code"] = selected_division

        # ---------------- POST ----------------
        if request.method == "POST":

            scale_id = request.POST.get("scale_id")
            scale_name = request.POST.get("scale_name", "").strip().upper()
            scale_type = request.POST.get("scale_type")

            if not scale_name:
                messages.error(request, "Scale Name is required.")
                return redirect("scale_master")

            duplicate = ScaleMaster.objects.filter(
                scale_name=scale_name,
                scale_type=scale_type,
                **scale_filter,
            )

            if scale_id:
                duplicate = duplicate.exclude(id=scale_id)

            if duplicate.exists():
                messages.error(request, "Scale already exists.")
                return redirect("scale_master")

            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)

            if scale_id:

                obj = get_object_or_404(
                    ScaleMaster,
                    id=scale_id,
                    **scale_filter,
                )

                obj.scale_name = scale_name
                obj.scale_type = scale_type
                obj.save()

                messages.success(request, "Scale Updated Successfully")

            else:

                ScaleMaster.objects.create(
                    plant=plant,
                    division=division,
                    scale_name=scale_name,
                    scale_type=scale_type,
                )

                messages.success(request, "Scale Added Successfully")

            return redirect("scale_master")

        # ---------------- LIST ----------------

        scales = ScaleMaster.objects.filter(**scale_filter).order_by(
            "scale_type",
            "scale_name",
        )

        return render(
            request,
            "metallurgy/add_scale_master.html",
            {
                "scales": scales,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to Scale Master")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def delete_scale_master(request, id):
    """Delete Scale"""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        scale_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        scale_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    if plant_code == "123":

        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code

        scale_filter["division__code"] = selected_division

    obj = get_object_or_404(
        ScaleMaster,
        id=id,
        **scale_filter,
    )

    obj.delete()

    messages.success(request, "Deleted Successfully")

    return redirect("scale_master")
