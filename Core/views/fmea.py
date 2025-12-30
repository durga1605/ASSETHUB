from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db.models import F
from ..models import FMEAPart, FMEAHistory, AssetLogs
from datetime import datetime, date
from django.utils.dateparse import parse_date
from datetime import timedelta, date
from django.db.models.functions import TruncDate
from django.db.models import Count
from django.db.models import Exists, OuterRef
from Accounts.models import Employee
from django.contrib.auth import logout
from dateutil.relativedelta import relativedelta
from ..tasks import send_completed_reviews_mail


@login_required
def dashboard(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        today = timezone.now().date()
        upcoming = today + timezone.timedelta(days=10)

        # PART COUNTS
        total = FMEAPart.objects.count()

        due_soon = FMEAPart.objects.filter(
            next_review_date__gte=today, next_review_date__lte=upcoming
        ).count()

        overdue = FMEAPart.objects.filter(next_review_date__lt=today).count()
        scheduled = max(0, total - (due_soon + overdue))
        completed = FMEAHistory.objects.filter(completed=True).count()

        # DAILY COMPLETED TREND (CHART)
        daily_completed = (
            FMEAHistory.objects.filter(
                review_date__month=today.month, review_date__year=today.year
            )
            .annotate(day=TruncDate("review_date"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )

        dates = [d["day"].strftime("%Y-%m-%d") for d in daily_completed]
        counts = [d["count"] for d in daily_completed]
        parts = FMEAPart.objects.order_by("next_review_date")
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
            FMEAPart.objects.values("customer")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        total_customers = parts.values("customer").distinct().count()
        return render(
            request,
            "FMEA/fmea_dashboard.html",
            {
                "page_title": "FMEA Dashboard",
                "total": total,
                "due_soon": due_soon,
                "overdue": overdue,
                "scheduled": scheduled,
                "completed": completed,  # KPI & chart ONLY
                "parts": parts_with_days,
                "daily_labels": dates,
                "daily_counts": counts,
                "customer_data": list(customer_data),
                "total_customers": total_customers,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def add_part(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        if request.method == "POST":
            part_no = request.POST.get("part_no")
            part_description = request.POST.get("part_description")
            last_review_date_str = request.POST.get("last_review_date")
            frequency_number = request.POST.get("frequency_number")
            frequency_unit = request.POST.get("frequency_unit")
            customer = request.POST.get("customer")
            comments = request.POST.get("comments")
            part_images = request.FILES.getlist("part_images")
            # Convert last_review_date to date object
            last_review_date = datetime.strptime(
                last_review_date_str, "%Y-%m-%d"
            ).date()

            # Create FMEAPart
            part = FMEAPart.objects.create(
                part_no=part_no,
                part_description=part_description,
                last_review_date=last_review_date,
                frequency_number=int(frequency_number) if frequency_number else None,
                frequency_unit=frequency_unit,
                comments=comments,
                customer=customer,
                image=part_images[0] if part_images else None,
                updated_by=request.user,
            )
            print("FILES:", request.FILES)
            print("IMAGES:", request.FILES.getlist("part_images"))

            # Create initial history
            FMEAHistory.objects.create(
                part=part,
                review_date=part.last_review_date,
                reviewer=request.user,
                comments=part.comments or "Initial entry",
                completed=False,
            )

            messages.success(request, "Part added successfully")
            return redirect("fmea_dashboard")

        return render(
            request,
            "FMEA/add_part.html",
            {
                "page_title": "FMEA",
                "action": "Add",
                "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def edit_part(request, part_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        part = get_object_or_404(FMEAPart, id=part_id)

        if request.method == "POST":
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

            part.comments = request.POST.get("comments")
            part.updated_by = request.user

            # Frequency number
            freq_num = request.POST.get("frequency_number")
            part.frequency_number = int(freq_num) if freq_num else None

            # Frequency unit from dropdown
            part.frequency_unit = request.POST.get("frequency_unit")
            part.image = request.FILES.get("part_images") or part.image
            part.save()
            messages.success(request, "Part updated successfully")
            return redirect("fmea_dashboard")

        return render(
            request,
            "FMEA/edit_part.html",
            {
                "page_title": "FMEA",
                "part": part,
                "action": "Edit",
                "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def delete_part(request, part_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        part = get_object_or_404(FMEAPart, id=part_id)
        if request.method == "POST":
            part.delete()
            messages.success(request, "Part deleted successfully")
            return redirect("fmea_dashboard")
        return render(request, "fmea/confirm_delete.html", {"part": part})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def completed_reviews(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        start = request.GET.get("start")
        end = request.GET.get("end")
        month = request.GET.get("month")
        year = request.GET.get("year")

        qs = FMEAHistory.objects.filter(completed=True)

        if start and end:
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
            qs = qs.filter(review_date__range=(start_date, end_date))

        if month:
            qs = qs.filter(review_date__month=int(month) + 1)

        if year:
            qs = qs.filter(review_date__year=int(year))

        if request.GET.get("send_mail") == "1":
            send_completed_reviews_mail(
                to_emails=["n.durgadevi@lgb.co.in"],
                context={
                    "completed": qs,
                    "start": start,
                    "end": end,
                },
            )

        return render(
            request,
            "FMEA/completed_records.html",
            {
                "page_title": "FMEA",
                "completed": qs,
                "start": start,
                "end": end,
                "month": month,
                "year": year,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def pending_reviews(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        today = timezone.now().date()
        pending = FMEAPart.objects.filter(next_review_date__lt=today).order_by(
            "next_review_date"
        )
        # 🔔 SEND MAIL (example condition)
        if request.GET.get("send_mail") == "1":
            send_completed_reviews_mail(
                to_emails=["n.durgadevi@lgb.co.in"],
                context={
                    "pending": pending,
                    "today": today,
                },
            )
        return render(
            request,
            "FMEA/pending_records.html",
            {"pending": pending, "today": today, "page_title": "FMEA"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def part_history(request, part_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        part = get_object_or_404(FMEAPart, id=part_id)

        history = part.history.all().order_by("created_at")[1:]

        if request.method == "POST":
            review_date = datetime.strptime(
                request.POST.get("review_date"), "%Y-%m-%d"
            ).date()

            # 1️⃣ Create history record
            FMEAHistory.objects.create(
                part=part,
                review_date=review_date,
                reviewer=request.user,
                comments=request.POST.get("comments"),
                completed=True,
            )

            # 2️⃣ Atomically update part
            FMEAPart.objects.filter(id=part.id).update(
                completed_cycles=F("completed_cycles") + 1,
                last_review_date=review_date,
                updated_by=request.user,
            )

            messages.success(request, "Review added. Cycle count updated.")
            return redirect("fmea_history", part_id=part.id)

        return render(
            request,
            "FMEA/history.html",
            {"part": part, "history": history, "page_title": "FMEA"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def upcoming_dues(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        today = timezone.now().date()
        upcoming_limit = today + timedelta(days=10)

        upcoming = FMEAPart.objects.filter(
            next_review_date__gte=today, next_review_date__lte=upcoming_limit
        ).order_by("next_review_date")
        # 🔔 SEND MAIL (example condition)
        if request.GET.get("send_mail") == "1":
            send_completed_reviews_mail(
                to_emails=["n.durgadevi@lgb.co.in"],
                context={"upcoming": upcoming, "today": today},
            )
        return render(
            request,
            "FMEA/upcoming_dues.html",
            {"page_title": "FMEA", "upcoming": upcoming, "today": today},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def add_review_for_due_parts(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        today = date.today()

        # Get parts that are overdue or due soon (next 10 days)
        completed_history = FMEAHistory.objects.filter(
            part=OuterRef("pk"),
            completed=True,
            review_date=OuterRef("next_review_date"),
        )

        # Get due parts WITHOUT completed history
        due_parts = (
            FMEAPart.objects.filter(next_review_date__isnull=False)
            .filter(next_review_date__lte=today + timedelta(days=10))
            .annotate(has_completed_review=Exists(completed_history))
            .filter(has_completed_review=False)
            .order_by("next_review_date")
        )

        if request.method == "POST":
            part_id = request.POST.get("part_id")
            review_date_str = request.POST.get("review_date")
            comments = request.POST.get("comments")

            part = get_object_or_404(FMEAPart, id=part_id)

            # Convert string to date
            review_date = datetime.strptime(review_date_str, "%Y-%m-%d").date()

            # Create FMEAHistory
            FMEAHistory.objects.create(
                part=part,
                reviewer=request.user,
                review_date=review_date,
                comments=comments,
                completed=True,
            )

            print("Created FMEAHistory for part:", part.part_no)

            # Update part last_review_date
            part.last_review_date = review_date
            part.comments = comments
            part.updated_by = request.user
            part.save()

            return redirect("add_review_due")  # reload page

        # Prepare days until next review
        for part in due_parts:
            part.days_until = (part.next_review_date - today).days

        return render(
            request,
            "FMEA/add_review.html",
            {
                "page_title": "FMEA",
                "due_parts": due_parts,
                "today": today,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def save_part(request):
    if request.method == "POST":
        part = FMEAPart.objects.create(comments=request.POST.get("comments"))

        images = request.FILES.getlist("part_images")
        for img in images:
            FMEAPart.objects.create(part=part, image=img)

        return redirect("success_page")


def part_list(request):
    parts = FMEAPart.objects.all().order_by("part_no")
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
    history = get_object_or_404(FMEAHistory, pk=pk)
    part = history.part

    if request.method == "POST":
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

    return redirect("fmea_completed")
