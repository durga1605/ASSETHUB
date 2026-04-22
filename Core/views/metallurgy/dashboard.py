"""Django views for metallurgy ticket and report management."""

import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.contrib.auth import logout
from django.views.decorators.csrf import csrf_exempt

from Accounts.models import Employee
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.metallurgy import (
    MetallurgyReport,
    MetallurgyTicket,
)


@login_required(login_url="signin")
def metallurgy_dashboard(request):
    """Render the metallurgy dashboard view for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}

        tickets = MetallurgyTicket.objects.filter(**plant_filter).order_by("-date")
        reports = (
            MetallurgyReport.objects.filter(**plant_filter)
            .select_related("ticket")
            .order_by("-inspected_date")
        )

        total_reports = reports.count()
        solved_tickets = reports.count()

        pending_tickets_count = (
            tickets.filter(status__in=["created", "received"])
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )

        one_week_ago = timezone.now().date() - timezone.timedelta(days=7)
        total_tickets = tickets.filter(date__gte=one_week_ago).count()
        new_this_week = total_tickets  # same as total created this week

        created_count = (
            tickets.filter(status="created")
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )
        received_count = (
            tickets.filter(status="received")
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )

        dates_qs = tickets.order_by("date").values_list("date", flat=True).distinct()
        dates = [d.strftime("%Y-%m-%d") for d in dates_qs]
        report_counts_by_date = [tickets.filter(date=d).count() for d in dates_qs]

        recent_tickets = tickets.order_by("-date")[:8]

        context = {
            "reports": reports,
            "total_reports": total_reports,
            "total_tickets": total_tickets,
            "created_count": created_count,
            "received_count": received_count,
            "solved_tickets": solved_tickets,
            "pending_tickets_count": pending_tickets_count,
            "new_this_week": new_this_week,
            "recent_tickets": recent_tickets,
            "dates_json": json.dumps(dates),
            "counts_json": json.dumps(report_counts_by_date),
        }

        return render(request, "metallurgy/metallurgy_dashboard.html", context)

    AssetLogs.log(request, "2", "Unauthorized access to metallurgy_dashboard")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def inspector_dashboard(request):
    """View verified metallurgy reports with linked ticket details for inspectors."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        reports = (
            MetallurgyReport.objects.select_related("ticket")
            .filter(**plant_filter, ticket__status="solved")
            .order_by("-ticket__id")
        )

        return render(
            request,
            "metallurgy_operator/metallury_inspector.html",
            {"reports": reports},
        )

    AssetLogs.log(request, "2", "Unauthorized access to inspector_dashboard")
    logout(request)
    return redirect("signin")


@csrf_exempt
def save_metallurgy_sheet(request):
    """Save the metallurgy test sheet JSON data."""
    if request.method == "POST":
        data = json.loads(request.body)
        report_no = data.get("report_no")
        sheet_json = data.get("sheet_data")

        try:
            ticket = MetallurgyTicket.objects.get(report_register_no=report_no)
            ticket.sheet_json = sheet_json
            ticket.save()
            CreateLog(request, "1", f"Saved metallurgy sheet for ticket {report_no}")
            return JsonResponse({"message": "Sheet saved successfully!"})
        except MetallurgyTicket.DoesNotExist:
            CreateLog(request, "2", f"Ticket not found for sheet save: {report_no}")
            return JsonResponse({"message": "Ticket not found."}, status=404)
    return JsonResponse({"message": "Invalid request"}, status=400)
