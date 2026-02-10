from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee, Plant


@login_required
def select_plant(request):
    employee = Employee.objects.get(employee_code=request.user)
    # decide plants to show
    if employee.all_plant_access:
        plants = Plant.objects.all()
    else:
        plants = employee.plant_access.all()

    if request.method == "POST":
        selected = request.POST.get("plant")
        print("Selected plant:", selected)

        request.session["selected_plant"] = selected
        return redirect("calibration_dashboard")

    return render(request, "select_plant/plant_select.html", {"plants": plants})
