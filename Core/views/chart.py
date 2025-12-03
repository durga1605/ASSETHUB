"""Views for displaying power consumption charts for assets."""

import json
from django.shortcuts import render, redirect
from django.utils.dateparse import parse_date
from django.db.models import Sum
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee
from ..models import Asset, PowerConsumption, AssetLogs


@login_required(login_url="signin")
def chart(request):
    """Display power consumption chart for selected assets."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c"]:
        machines = Asset.objects.all()  # ✅ use assets instead of Machine
        chart_data = []
        date_list = []

        selected_machines = request.GET.getlist("machine_id")
        from_date = request.GET.get("from_date")
        to_date = request.GET.get("to_date")

        if selected_machines and from_date and to_date:
            from_date = parse_date(from_date)
            to_date = parse_date(to_date)

            date_range = PowerConsumption.objects.filter(
                machine__machine_id__in=selected_machines,  # ✅ match on machine_id
                date__range=(from_date, to_date),
            ).order_by("date")

            unique_dates = sorted(set(p.date for p in date_range))
            date_list = [d.strftime("%Y-%m-%d") for d in unique_dates]

            for machine_id in selected_machines:
                machine_data = []
                for d in unique_dates:
                    pc = date_range.filter(
                        machine__machine_id=machine_id, date=d
                    ).aggregate(total=Sum("power_kwh"))["total"]
                    machine_data.append(pc if pc else 0)

                chart_data.append({"name": machine_id, "data": machine_data})

        context = {
            "machines": machines,
            "date_list": json.dumps(date_list),
            "chart_data": json.dumps(chart_data),
        }
        return render(request, "powerconsumption/chart.html", context)
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")
