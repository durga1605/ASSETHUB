from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee, Plant, Division
from ..models import AssetLogs
from django.contrib.auth import logout


@login_required
def select_plant(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    user_plant = employee.plant.code

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # Plant visibility
        if user_role == "4b":
            if user_plant == "034":
                plants = Plant.objects.filter(code__in=["034", "121", "120"])
            else:
                plants = Plant.objects.filter(code=user_plant)
        else:
            plants = Plant.objects.all()

        # Set default plant in session when first login
        if "selected_plant" not in request.session:
            request.session["selected_plant"] = user_plant

        if request.method == "POST":
            selected_plant = request.POST.get("plant")
            selected_division = request.POST.get("division")

            request.session["selected_plant"] = selected_plant

            if selected_plant == "123":
                request.session["selected_division"] = selected_division
            else:
                request.session.pop("selected_division", None)

            return redirect("index")

        return render(
            request,
            "select_plant/plant_select.html",
            {
                "plants": plants,
                "divisions": Division.objects.all(),
            },
        )

    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")
