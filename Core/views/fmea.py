from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db.models import F
from ..models import FMEAPart, FMEAHistory
from datetime import datetime, date
from django.utils.dateparse import parse_date
from datetime import timedelta, date
from django.db.models.functions import TruncDate
from django.db.models import Count


@login_required
def dashboard(request):
    today = timezone.now().date()

    start = request.GET.get("start")
    end = request.GET.get("end")
    month = request.GET.get("month")  # 0–11
    year = request.GET.get("year")  # YYYY

    upcoming = today + timezone.timedelta(days=10)
    total = FMEAPart.objects.count()
    due_soon = FMEAPart.objects.filter(
        next_review_date__lte=upcoming, next_review_date__gte=today
    ).count()
    overdue = FMEAPart.objects.filter(next_review_date__lt=today).count()
    completed = FMEAPart.objects.filter(
        last_review_date__gte=F("next_review_date")
    ).count()

    daily_completed = (
        FMEAPart.objects.filter(
            last_review_date__month=today.month,
            last_review_date__year=today.year,
            last_review_date__gte=F("next_review_date"),
        )
        .annotate(day=TruncDate("last_review_date"))
        .values("day")
        .annotate(count=Count("id"))
        .order_by("day")
    )

    dates = [entry["day"].strftime("%Y-%m-%d") for entry in daily_completed]
    counts = [entry["count"] for entry in daily_completed]

    parts = FMEAPart.objects.all()

    # Start Date filter
    if start:
        parts = parts.filter(next_review_date__gte=start)

    # End Date filter
    if end:
        parts = parts.filter(next_review_date__lte=end)

    # Month + Year filter
    if month != "" and month is not None and year:
        # month comes as 0-11, Django expects 1-12
        parts = parts.filter(
            next_review_date__month=int(month) + 1,
            next_review_date__year=int(year),
        )
    elif year:  # If only year is selected
        parts = parts.filter(next_review_date__year=int(year))

    # Sorting
    parts = parts.order_by("next_review_date")

    parts_with_days = []
    for p in parts:
        if p.next_review_date:
            days_until = (p.next_review_date - today).days
        else:
            days_until = None

        parts_with_days.append({"part": p, "days_until": days_until})

    return render(
        request,
        "FMEA/fmea_dashboard.html",
        {
            "total": total,
            "due_soon": due_soon,
            "overdue": overdue,
            "completed": completed,
            "parts": parts_with_days,
            "today": today,
            "daily_labels": dates,
            "daily_counts": counts,
            # Send filters back to template (optional)
            "start": start,
            "end": end,
            "month": month,
            "year": year,
        },
    )


@login_required
def add_part(request):
    if request.method == "POST":
        part_no = request.POST.get("part_no")
        part_description = request.POST.get("part_description")
        last_review_date_str = request.POST.get("last_review_date")
        frequency_number = request.POST.get("frequency_number")
        frequency_unit = request.POST.get("frequency_unit")
        customer = request.POST.get("customer")
        comments = request.POST.get("comments")

        # Convert last_review_date to date object
        last_review_date = datetime.strptime(last_review_date_str, "%Y-%m-%d").date()

        # Create FMEAPart
        part = FMEAPart.objects.create(
            part_no=part_no,
            part_description=part_description,
            last_review_date=last_review_date,
            frequency_number=int(frequency_number) if frequency_number else None,
            frequency_unit=frequency_unit,
            comments=comments,
            customer=customer,
            updated_by=request.user,
        )

        # Create initial history
        FMEAHistory.objects.create(
            part=part,
            review_date=part.last_review_date,
            reviewer=request.user,
            comments=part.comments or "Initial entry",
        )

        messages.success(request, "Part added successfully")
        return redirect("fmea_dashboard")

    return render(
        request,
        "FMEA/add_part.html",
        {"action": "Add", "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES},
    )


@login_required
def edit_part(request, part_id):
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
        part.comments = request.POST.get("comments")
        part.updated_by = request.user

        # Frequency number
        freq_num = request.POST.get("frequency_number")
        part.frequency_number = int(freq_num) if freq_num else None

        # Frequency unit from dropdown
        part.frequency_unit = request.POST.get("frequency_unit")

        part.save()
        messages.success(request, "Part updated successfully")
        return redirect("fmea_dashboard")

    return render(
        request,
        "FMEA/edit_part.html",
        {
            "part": part,
            "action": "Edit",
            "frequency_choices": FMEAPart.FREQUENCY_UNIT_CHOICES,
        },
    )


@login_required
def delete_part(request, part_id):
    part = get_object_or_404(FMEAPart, id=part_id)
    if request.method == "POST":
        part.delete()
        messages.success(request, "Part deleted successfully")
        return redirect("fmea_dashboard")
    return render(request, "fmea/confirm_delete.html", {"part": part})


@login_required
def completed_reviews(request):

    start = request.GET.get("start")  # yyyy-mm-dd
    end = request.GET.get("end")  # yyyy-mm-dd
    month = request.GET.get("month")  # 0–11

    completed_history = []

    for part in FMEAPart.objects.all():

        history = list(part.history.all().order_by("created_at"))

        if len(history) <= 1:
            continue

        # Exclude initial entry
        actual_reviews = history[1:]

        completed_history.extend(actual_reviews)

    filtered_reviews = []

    for review in completed_history:

        rd = review.review_date  # datetime/date object
        if not rd:
            continue

        # Start date filter
        if start:
            if rd < datetime.strptime(start, "%Y-%m-%d").date():
                continue

        # End date filter
        if end:
            if rd > datetime.strptime(end, "%Y-%m-%d").date():
                continue

        # Month filter
        if month not in ("", None):
            if rd.month != (int(month) + 1):  # month +1 because Django uses 1–12
                continue

        filtered_reviews.append(review)

    # Sort final results
    filtered_reviews.sort(key=lambda x: x.review_date, reverse=True)

    return render(
        request,
        "FMEA/completed_records.html",
        {
            "completed": filtered_reviews,
            "start": start,
            "end": end,
            "month": month,
        },
    )


@login_required
def pending_reviews(request):
    today = timezone.now().date()
    pending = FMEAPart.objects.filter(next_review_date__lt=today).order_by(
        "next_review_date"
    )
    return render(
        request, "FMEA/pending_records.html", {"pending": pending, "today": today}
    )


@login_required
def part_history(request, part_id):
    part = get_object_or_404(FMEAPart, id=part_id)
    history = part.history.all()

    if request.method == "POST":
        review_date_str = request.POST.get("review_date")
        comments = request.POST.get("comments")

        # Convert string → date
        review_date = datetime.strptime(review_date_str, "%Y-%m-%d").date()

        FMEAHistory.objects.create(
            part=part, review_date=review_date, reviewer=request.user, comments=comments
        )

        part.last_review_date = review_date  # now proper date
        part.comments = comments
        part.updated_by = request.user
        part.save()

        messages.success(request, "History added and part updated")
        return redirect("fmea_history", part_id=part.id)

    return render(request, "FMEA/history.html", {"part": part, "history": history})


@login_required
def upcoming_dues(request):
    today = timezone.now().date()
    upcoming_limit = today + timedelta(days=10)

    upcoming = FMEAPart.objects.filter(
        next_review_date__gte=today, next_review_date__lte=upcoming_limit
    ).order_by("next_review_date")

    return render(
        request, "FMEA/upcoming_dues.html", {"upcoming": upcoming, "today": today}
    )


@login_required
def add_review_for_due_parts(request):
    today = date.today()

    # Get parts that are overdue or due soon (next 10 days)
    due_parts = (
        FMEAPart.objects.filter(next_review_date__isnull=False)
        .filter(next_review_date__lte=today + timedelta(days=10))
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
            part=part, reviewer=request.user, review_date=review_date, comments=comments
        )

        # Update part last_review_date
        part.last_review_date = review_date
        part.comments = comments
        part.updated_by = request.user
        part.save()

        return redirect("add_review_due")  # reload page

    # Prepare days until next review
    for part in due_parts:
        part.days_until = (part.next_review_date - today).days

    return render(request, "FMEA/add_review.html", {"due_parts": due_parts})
