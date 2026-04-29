"""Django views for PFMEA (Process Failure Mode and Effects Analysis)"""

import traceback
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db.models import F
from django.utils.dateparse import parse_date
from django.db.models.functions import TruncDate
from django.db.models import Count
from django.db.models import Exists, OuterRef
from django.contrib.auth import logout

from Core.utils.createLog import CreateLog
from Accounts.models import Employee
from ..models.extra import AssetLogs
from ..models.fmea import FMEAPart, FMEAHistory


@login_required
def dashboard(request):
    """View to display the PFMEA dashboard with KPIs, charts, selection."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        today = timezone.now().date()
        upcoming = today + timezone.timedelta(days=10)

        # PART COUNTS
        total = FMEAPart.objects.filter(**plant_filter).count()
        due_soon = FMEAPart.objects.filter(
            **plant_filter,
            next_review_date__gte=today,
            next_review_date__lte=upcoming,
        ).count()

        overdue = FMEAPart.objects.filter(
            **plant_filter, next_review_date__lt=today
        ).count()
        scheduled = max(0, total - (due_soon + overdue))
        completed = FMEAHistory.objects.filter(**plant_filter, completed=True).count()
        approved_parts = (
            FMEAHistory.objects.filter(**plant_filter, approval_status="approved")
            .values("part")
            .distinct()
            .count()
        )
        # DAILY COMPLETED TREND (CHART)
        daily_completed = (
            FMEAHistory.objects.filter(
                **plant_filter,
                review_date__month=today.month,
                review_date__year=today.year,
            )
            .annotate(day=TruncDate("review_date"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )

        dates = [d["day"].strftime("%Y-%m-%d") for d in daily_completed]
        counts = [d["count"] for d in daily_completed]
        parts = FMEAPart.objects.filter(**plant_filter).order_by("next_review_date")
        parts_with_days = [
            {
                "part": p,
                "days_until": (
                    (p.next_review_date - today).days if p.next_review_date else None
                ),
            }
            for p in parts
        ]
        customer_data = (
            FMEAPart.objects.filter(**plant_filter)
            .values("customer")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        total_customers = parts.values("customer").distinct().count()
        AssetLogs.log(request, "7", "Viewed FMEA dashboard")
        return render(
            request,
            "FMEA/fmea_dashboard.html",
            {
                "page_title": "PFMEA Review Dashboard",
                "total": total,
                "due_soon": due_soon,
                "overdue": overdue,
                "scheduled": scheduled,
                "completed": completed,  # KPI & chart ONLY
                "parts": parts_with_days,
                "approved_parts": approved_parts,
                "daily_labels": dates,
                "daily_counts": counts,
                "customer_data": list(customer_data),
                "total_customers": total_customers,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def add_part(request):
    """View to add a new part for PFMEA, allowing part images."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        if request.method == "POST":
            try:
                part_no = request.POST.get("part_no", "").upper()
                part_description = request.POST.get("part_description", "").upper()
                last_review_date_str = request.POST.get("last_review_date")
                frequency_number = request.POST.get("frequency_number")
                frequency_unit = request.POST.get("frequency_unit")
                customer = request.POST.get("customer", "").upper()
                comments = request.POST.get("comments", "").upper()
                part_images = request.FILES.getlist("part_images")

                last_review_date = datetime.strptime(
                    last_review_date_str, "%Y-%m-%d"
                ).date()

                part = FMEAPart.objects.create(
                    plant=employee.plant,
                    part_no=part_no,
                    part_description=part_description,
                    last_review_date=last_review_date,
                    frequency_number=(
                        int(frequency_number) if frequency_number else None
                    ),
                    frequency_unit=frequency_unit,
                    comment=comments,
                    customer=customer,
                    image=part_images[0] if part_images else None,
                    updated_by=request.user,
                )

                FMEAHistory.objects.create(
                    plant=employee.plant,
                    part=part,
                    review_date=part.last_review_date,
                    reviewer=request.user,
                    comments=part.comment or "Initial entry",
                    completed=False,
                )

                # ✅ log AFTER creation
                AssetLogs.log(request, "1", f"Created FMEA part {part.part_no}")
                CreateLog(request, "1", f"Created FMEA part {part.part_no}")

                messages.success(request, "Part added successfully")
                return redirect("fmea_dashboard")
            except Exception as e:
                CreateLog(request, "2", f"Failed to add FMEA part: {str(e)}")
                raise

        # ✅ GET render only
        return render(
            request,
            "FMEA/add_part.html",
            {
                "page_title": "PFMEA",
                "action": "Add",
                "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def edit_part(request, part_id):
    """View to edit an existing part for PFMEA, allowing updates to part details and images."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        part = get_object_or_404(FMEAPart, id=part_id)

        if request.method == "POST":
            try:
                part.part_no = request.POST.get("part_no")
                part.part_description = request.POST.get("part_description")

                # Handle last_review_date safely
                last_review_date_str = request.POST.get("last_review_date")
                part.last_review_date = (
                    parse_date(last_review_date_str) if last_review_date_str else None
                )
                part.customer = request.POST.get("customer")
                if part.customer is not None:
                    part.customer = part.customer

                part.comment = request.POST.get("comments")
                part.updated_by = request.user

                # Frequency number
                freq_num = request.POST.get("frequency_number")
                part.frequency_number = int(freq_num) if freq_num else None

                # Frequency unit from dropdown
                part.frequency_unit = request.POST.get("frequency_unit")
                part.image = request.FILES.get("part_images") or part.image
                part.save()
                CreateLog(request, "1", f"Updated FMEA part {part.part_no}")
                messages.success(request, "Part updated successfully")
                return redirect("fmea_dashboard")
            except Exception as e:
                CreateLog(
                    request, "2", f"Failed to update FMEA part {part.part_no}: {str(e)}"
                )
                raise
        AssetLogs.log(request, "3", f"Updated FMEA part {part.part_no}")
        return render(
            request,
            "FMEA/edit_part.html",
            {
                "page_title": "PFMEA",
                "part": part,
                "action": "Edit",
                "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def delete_part(request, part_id):
    """View to delete a part from PFMEA, with confirmation."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        part = get_object_or_404(FMEAPart, id=part_id)
        if request.method == "POST":
            try:
                part.delete()
                AssetLogs.log(request, "4", f"Deleted FMEA part {part.part_no}")
                CreateLog(request, "1", f"Deleted FMEA part {part.part_no}")
                messages.success(request, "Part deleted successfully")
                return redirect("fmea_dashboard")
            except Exception as e:
                CreateLog(
                    request, "2", f"Failed to delete FMEA part {part.part_no}: {str(e)}"
                )
                raise
        return render(request, "fmea/confirm_delete.html", {"part": part})

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def completed_reviews(request):
    """View to list completed FMEA reviews with plant selection."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        start = request.GET.get("start")
        end = request.GET.get("end")
        month = request.GET.get("month")
        year = request.GET.get("year")

        qs = FMEAHistory.objects.filter(**plant_filter, completed=True)

        if start and end:
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
            qs = qs.filter(review_date__range=(start_date, end_date))

        if month:
            qs = qs.filter(review_date__month=int(month) + 1)

        if year:
            qs = qs.filter(review_date__year=int(year))
        AssetLogs.log(request, "7", "Viewed completed FMEA reviews")
        return render(
            request,
            "FMEA/completed_records.html",
            {
                "page_title": "PFMEA",
                "completed": qs,
                "start": start,
                "end": end,
                "month": month,
                "year": year,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def pending_reviews(request):
    """View to list pending FMEA reviews with filtering options"""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        today = timezone.now().date()

        pending = FMEAPart.objects.filter(
            **plant_filter, next_review_date__lt=today
        ).order_by("next_review_date")

        # 🔹 enrich each object
        for p in pending:
            p.days_until = (p.next_review_date - today).days

            if p.days_until < 0:
                p.status = "Overdue"
                p.days_display = abs(p.days_until)
            else:
                p.status = "Due Soon"
                p.days_display = p.days_until
        AssetLogs.log(request, "7", "Viewed pending FMEA reviews")
        return render(
            request,
            "FMEA/pending_records.html",
            {
                "pending": pending,
                "today": today,
                "page_title": "PFMEA",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def part_history(request, part_id):
    """View to display the review history of a specific part for PFMEA,."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        part = get_object_or_404(FMEAPart, id=part_id)

        history = part.history.all().order_by("created_at")[1:]

        if request.method == "POST":
            try:
                review_date = datetime.strptime(
                    request.POST.get("review_date"), "%Y-%m-%d"
                ).date()

                # 1️⃣ Create history record
                FMEAHistory.objects.create(
                    plant=employee.plant,
                    part=part,
                    review_date=review_date,
                    reviewer=request.user,
                    comments=request.POST.get("comments"),
                    completed=True,
                )

                # 2️⃣ Atomically update part
                FMEAPart.objects.filter(**plant_filter, id=part.id).update(
                    completed_cycles=F("completed_cycles") + 1,
                    last_review_date=review_date,
                    updated_by=request.user,
                )

                CreateLog(request, "1", f"Added review for FMEA part {part.part_no}")
                messages.success(request, "Review added. Cycle count updated.")
                return redirect("fmea_history", part_id=part.id)
            except Exception as e:
                CreateLog(
                    request,
                    "2",
                    f"Failed to add review for FMEA part {part.part_no}: {str(e)}",
                )
                raise
        AssetLogs.log(request, "5", f"Added review for part {part.part_no}")
        return render(
            request,
            "FMEA/history.html",
            {"part": part, "history": history, "page_title": "PFMEA"},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def upcoming_dues(request):
    """View to list parts with upcoming FMEA reviews, showing days until next review and status."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        today = timezone.now().date()
        upcoming_limit = today + timedelta(days=10)

        upcoming = FMEAPart.objects.filter(
            **plant_filter,
            next_review_date__gte=today,
            next_review_date__lte=upcoming_limit,
        ).order_by("next_review_date")
        return render(
            request,
            "FMEA/upcoming_dues.html",
            {"page_title": "PFMEA", "upcoming": upcoming, "today": today},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def add_review_for_due_parts(request):
    """View to add a review for parts that are due comments."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        today = date.today()

        # Get parts that are overdue or due soon (next 10 days)
        completed_history = FMEAHistory.objects.filter(
            **plant_filter,
            part=OuterRef("pk"),
            completed=True,
            review_date=OuterRef("next_review_date"),
        )

        # Get due parts WITHOUT completed history
        due_parts = (
            FMEAPart.objects.filter(**plant_filter, next_review_date__isnull=False)
            .filter(**plant_filter, next_review_date__lte=today + timedelta(days=10))
            .annotate(has_completed_review=Exists(completed_history))
            .filter(**plant_filter, has_completed_review=False)
            .order_by("next_review_date")
        )

        if request.method == "POST":
            try:
                part_id = request.POST.get("part_id")
                review_date_str = request.POST.get("review_date")
                comments = request.POST.get("comments", "").upper()

                part = get_object_or_404(FMEAPart, id=part_id)

                # Convert string to date
                review_date = datetime.strptime(review_date_str, "%Y-%m-%d").date()

                # Create FMEAHistory
                FMEAHistory.objects.create(
                    plant=employee.plant,
                    part=part,
                    reviewer=request.user,
                    review_date=review_date,
                    comments=comments,
                    completed=True,
                )

                # Update part last_review_date
                part.last_review_date = review_date
                part.comments = comments
                part.updated_by = request.user
                part.save()
                AssetLogs.log(request, "5", f"Added due review for part {part.part_no}")
                CreateLog(
                    request, "1", f"Added due review for FMEA part {part.part_no}"
                )
                messages.success(request, "Review added successfully")
                return redirect("add_review_due")  # reload page
            except Exception as e:
                CreateLog(
                    request, "2", f"Failed to add due review for FMEA part: {str(e)}"
                )
                raise

        # Prepare days until next review
        for part in due_parts:
            part.days_until = (part.next_review_date - today).days

        return render(
            request,
            "FMEA/add_review.html",
            {
                "page_title": "PFMEA",
                "due_parts": due_parts,
                "today": today,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def save_part(request):
    """View to save a new part for PFMEA, handling form submission and file uploads."""
    employee = Employee.objects.get(employee_code=request.user)
    if request.method == "POST":
        try:
            part = FMEAPart.objects.create(
                plant=employee.plant, comments=request.POST.get("comments")
            )

            images = request.FILES.getlist("part_images")
            for img in images:
                FMEAPart.objects.create(plant=employee.plant, part=part, image=img)

            CreateLog(request, "1", "Saved FMEA part with images")
            return redirect("success_page")
        except Exception:
            CreateLog(
                request, "2", f"Failed to save FMEA part: {str(traceback.format_exc())}"
            )
            raise
    return JsonResponse({"error": "Invalid request"}, status=400)


def part_list(request):
    """View to list parts for PFMEA, showing details and images."""
    employee = Employee.objects.get(employee_code=request.user)

    parts = FMEAPart.objects.filter(plant=employee.plant).order_by("part_no")
    return render(
        request,
        "FMEA/part_list.html",
        {
            "parts": parts,
            "today": date.today(),
        },
    )


@login_required
def fmea_review_action(request, pk):
    """View to handle approval of an FMEA review, updating  accordingly."""
    history = get_object_or_404(FMEAHistory, pk=pk)
    part = history.part

    if request.method == "POST":
        try:
            history.approval_status = "approved"
            history.approved_by = request.user
            history.approved_at = timezone.now()
            history.save()

            part.approval_status = "approved"
            part.last_review_date = history.review_date
            part.next_review_date = history.review_date + relativedelta(
                **{part.frequency_unit: part.frequency_number}
            )
            part.save()
            AssetLogs.log(request, "6", f"Approved FMEA review for part {part.part_no}")
            CreateLog(request, "1", f"Approved FMEA review for part {part.part_no}")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to approve FMEA review for part {part.part_no}: {str(e)}",
            )
            raise
    return redirect("fmea_completed")
