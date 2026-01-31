from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee, Plant


@login_required
def select_plant(request):

    plants = Plant.objects.all()

    if request.method == "POST":
        plant_code = request.POST.get("plant")

        request.session["plant_code"] = plant_code

        # Optional: also save to employee profile
        emp = Employee.objects.get(employee_code=request.user)
        emp.plant_id = plant_code
        emp.save()

        return redirect("dashboard")

    return render(request, "plant.html", {"plants": plants})
