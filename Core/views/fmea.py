from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db.models import F
from ..models import FMEAPart, FMEAHistory
from datetime import datetime
from django.utils.dateparse import parse_date
from datetime import timedelta


@login_required
def dashboard(request):
    today = timezone.now().date()
    upcoming = today + timezone.timedelta(days=10)

    total = FMEAPart.objects.count()
    due_soon = FMEAPart.objects.filter(
        next_review_date__lte=upcoming, next_review_date__gte=today
    ).count()
    overdue = FMEAPart.objects.filter(next_review_date__lt=today).count()
    completed = FMEAPart.objects.filter(
        last_review_date__gte=F("next_review_date")
    ).count()

    parts = FMEAPart.objects.all().order_by("next_review_date")

    # Add days_until_next_review to each part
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
def edit_part(request, pk):
    part = get_object_or_404(FMEAPart, pk=pk)

    if request.method == "POST":
        part.part_no = request.POST.get("part_no")
        part.part_description = request.POST.get("part_description")

        # Handle last_review_date safely
        last_review_date_str = request.POST.get("last_review_date")
        part.last_review_date = (
            parse_date(last_review_date_str) if last_review_date_str else None
        )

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
def delete_part(request, pk):
    part = get_object_or_404(FMEAPart, pk=pk)
    if request.method == "POST":
        part.delete()
        messages.success(request, "Part deleted successfully")
        return redirect("fmea_dashboard")
    return render(request, "fmea/confirm_delete.html", {"part": part})


@login_required
def completed_reviews(request):
    completed = FMEAPart.objects.filter(last_review_date__isnull=False).order_by(
        "-last_review_date"
    )
    return render(request, "FMEA/completed_records.html", {"completed": completed})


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
def part_history(request, pk):
    part = get_object_or_404(FMEAPart, pk=pk)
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
        return redirect("fmea_history", pk=part.pk)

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
