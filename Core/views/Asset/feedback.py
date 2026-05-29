"""Views for machine feedback question master and operator feedback."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from Accounts.models import Employee, Plant
from Core.models.asset import MachineMaster
from Core.models.extra import AssetLogs
from Core.models.asset import (
    MachineFeedbackAnswer,
    MachineFeedbackQuestionMaster,
    MachineFeedbackResponse,
)
from Core.utils.createLog import CreateLog
from Core.views.Asset.asset_list import _resolve_plant_filter

ALLOWED_ROLES = ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]
OPTION_TYPES = {"multi_select", "radio", "checkbox"}
QUESTION_TYPE_VALUES = {c[0] for c in MachineFeedbackQuestionMaster.QUESTION_TYPES}


def _get_access_context(request):
    """Return employee and plant filter, or redirect response if unauthorized."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to machine feedback")
        logout(request)
        return None, None, redirect("signin")

    selected_plant = request.session.get("selected_plant")
    plant_filter = _resolve_plant_filter(employee, user_role, selected_plant)
    if not plant_filter:
        return None, None, redirect("select_plant")
    return employee, plant_filter, None


def _submitter_username(request):
    """Return JSON-safe submitter identifier (User FK is not serializable)."""
    if request.user.is_authenticated:
        return request.user.username
    return "Unknown"


def _parse_options(raw_options):
    """Parse newline or comma separated options into a list."""
    if not raw_options:
        return []
    if raw_options.strip().startswith("["):
        try:
            parsed = json.loads(raw_options)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass
    parts = []
    for line in raw_options.replace(",", "\n").splitlines():
        value = line.strip()
        if value:
            parts.append(value)
    return parts


@login_required(login_url="signin")
def machine_feedback_question_master(request):
    """Create and manage feedback question master records."""
    employee, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return redirect_resp

    if request.method == "POST":
        question_text = request.POST.get("question_text", "").strip()
        question_type = request.POST.get("question_type", "").strip()
        options = _parse_options(request.POST.get("options", ""))
        display_order = request.POST.get("display_order", "0").strip() or "0"
        is_required = request.POST.get("is_required") == "on"

        if not question_text:
            messages.error(request, "Question text is required.")
        elif question_type not in QUESTION_TYPE_VALUES:
            messages.error(request, "Invalid question type.")
        elif question_type in OPTION_TYPES and not options:
            messages.error(request, "Options are required for this question type.")
        else:
            try:
                order_value = int(display_order)
            except ValueError:
                order_value = 0

            MachineFeedbackQuestionMaster.objects.create(
                plant=employee.plant,
                question_text=question_text,
                question_type=question_type,
                options=options,
                display_order=order_value,
                is_required=is_required,
                is_active=True,
            )
            CreateLog(request, "1", f"Created feedback question: {question_text[:40]}")
            messages.success(request, "Feedback question created successfully.")
            return redirect("machine_feedback_question_master")

    questions = MachineFeedbackQuestionMaster.objects.filter(
        **plant_filter, is_active=True
    )
    return render(
        request,
        "mbd_machine/feedback_question_master.html",
        {
            "questions": questions,
            "question_types": MachineFeedbackQuestionMaster.QUESTION_TYPES,
        },
    )


@login_required(login_url="signin")
@require_POST
def machine_feedback_question_edit(request, question_id):
    """Edit an existing feedback question."""
    _, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return redirect_resp

    question = get_object_or_404(
        MachineFeedbackQuestionMaster, id=question_id, **plant_filter
    )
    question_text = request.POST.get("question_text", "").strip()
    question_type = request.POST.get("question_type", "").strip()
    options = _parse_options(request.POST.get("options", ""))
    display_order = request.POST.get("display_order", "0").strip() or "0"
    is_required = request.POST.get("is_required") == "on"

    if not question_text or question_type not in QUESTION_TYPE_VALUES:
        messages.error(request, "Invalid question data.")
    elif question_type in OPTION_TYPES and not options:
        messages.error(request, "Options are required for this question type.")
    else:
        try:
            order_value = int(display_order)
        except ValueError:
            order_value = question.display_order

        question.question_text = question_text
        question.question_type = question_type
        question.options = options
        question.display_order = order_value
        question.is_required = is_required
        question.save()
        CreateLog(request, "1", f"Updated feedback question ID: {question_id}")
        messages.success(request, "Feedback question updated.")

    return redirect("machine_feedback_question_master")


@login_required(login_url="signin")
@require_POST
def machine_feedback_question_delete(request, question_id):
    """Soft-delete feedback question by marking inactive."""
    _, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return redirect_resp

    question = get_object_or_404(
        MachineFeedbackQuestionMaster, id=question_id, **plant_filter
    )
    question.is_active = False
    question.save(update_fields=["is_active"])
    CreateLog(request, "1", f"Deactivated feedback question ID: {question_id}")
    messages.success(request, "Feedback question removed.")
    return redirect("machine_feedback_question_master")


@login_required(login_url="signin")
@require_GET
def machine_feedback_questions_api(request, machine_id):
    """Return active feedback questions for a machine."""
    employee, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return JsonResponse({"ok": False, "message": "Unauthorized"}, status=401)

    machine = get_object_or_404(MachineMaster, id=machine_id, **plant_filter)
    questions = MachineFeedbackQuestionMaster.objects.filter(
        **plant_filter, is_active=True
    ).order_by("display_order", "id")

    payload = []
    for question in questions:
        payload.append(
            {
                "id": question.id,
                "text": question.question_text,
                "type": question.question_type,
                "options": question.options or [],
                "required": question.is_required,
                "display_order": question.display_order,
            }
        )

    return JsonResponse(
        {
            "ok": True,
            "machine": {
                "id": str(machine.id),
                "machine_unique_id": machine.machine_unique_id,
                "machine_name": machine.machine_name,
            },
            "questions": payload,
            "submitted_by": _submitter_username(request),
        }
    )


@login_required(login_url="signin")
@require_POST
def machine_feedback_submit_api(request, machine_id):
    """Save feedback answers for a machine."""
    employee, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return JsonResponse({"ok": False, "message": "Unauthorized"}, status=401)

    machine = get_object_or_404(MachineMaster, id=machine_id, **plant_filter)

    try:
        body = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"ok": False, "message": "Invalid request body."}, status=400
        )

    answers_payload = body.get("answers", [])
    if not isinstance(answers_payload, list) or not answers_payload:
        return JsonResponse(
            {"ok": False, "message": "At least one answer is required."},
            status=400,
        )

    active_questions = {
        q.id: q
        for q in MachineFeedbackQuestionMaster.objects.filter(
            **plant_filter, is_active=True
        )
    }

    if not active_questions:
        return JsonResponse(
            {"ok": False, "message": "No active feedback questions configured."},
            status=400,
        )

    response_row = MachineFeedbackResponse.objects.create(
        machine=machine,
        plant=machine.plant,
        submitted_by=_submitter_username(request),
    )

    saved_count = 0
    for item in answers_payload:
        if not isinstance(item, dict):
            continue
        question_id = item.get("question_id")
        if question_id not in active_questions:
            continue

        question = active_questions[question_id]
        value = item.get("value")
        if question.is_required and (
            value is None or value == "" or value == [] or value == {}
        ):
            response_row.delete()
            return JsonResponse(
                {
                    "ok": False,
                    "message": f"Answer required: {question.question_text}",
                },
                status=400,
            )

        MachineFeedbackAnswer.objects.create(
            response=response_row,
            question=question,
            answer_value={"value": value},
        )
        saved_count += 1

    if saved_count == 0:
        response_row.delete()
        return JsonResponse(
            {"ok": False, "message": "No valid answers submitted."},
            status=400,
        )

    CreateLog(
        request,
        "1",
        f"Feedback submitted for machine {machine.id} ({saved_count} answers)",
    )
    return JsonResponse(
        {
            "ok": True,
            "message": "Feedback submitted successfully.",
            "response_id": str(response_row.id),
        }
    )


@login_required(login_url="signin")
def machine_feedback_history(request):
    """Display feedback submission history."""
    _, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return redirect_resp

    machine_id = request.GET.get("machine_id", "").strip()
    machine_ids = MachineMaster.objects.filter(**plant_filter).values_list(
        "id", flat=True
    )
    responses = MachineFeedbackResponse.objects.filter(
        machine_id__in=machine_ids
    ).select_related("machine")

    if machine_id:
        responses = responses.filter(machine_id=machine_id)

    history_rows = []
    for row in responses[:500]:
        history_rows.append(
            {
                "id": str(row.id),
                "machine_id": str(row.machine_id),
                "machine_unique_id": row.machine.machine_unique_id,
                "machine_name": row.machine.machine_name,
                "submitted_at": row.submitted_at,
                "submitted_by": row.submitted_by,
            }
        )

    return render(
        request,
        "mbd_machine/feedback_history.html",
        {
            "history_rows": history_rows,
            "filter_machine_id": machine_id,
        },
    )


@login_required(login_url="signin")
@require_GET
def machine_feedback_response_detail_api(request, response_id):
    """Return answers for one feedback submission."""
    _, plant_filter, redirect_resp = _get_access_context(request)
    if redirect_resp:
        return JsonResponse({"ok": False, "message": "Unauthorized"}, status=401)

    machine_ids = MachineMaster.objects.filter(**plant_filter).values_list(
        "id", flat=True
    )
    response_row = get_object_or_404(
        MachineFeedbackResponse.objects.select_related("machine"),
        id=response_id,
        machine_id__in=machine_ids,
    )
    answers = response_row.answers.select_related("question").order_by(
        "question__display_order", "id"
    )

    answer_rows = []
    for answer in answers:
        answer_rows.append(
            {
                "question": answer.question.question_text,
                "type": answer.question.question_type,
                "value": answer.answer_value.get("value"),
            }
        )

    return JsonResponse(
        {
            "ok": True,
            "response": {
                "id": str(response_row.id),
                "machine_id": str(response_row.machine_id),
                "machine_unique_id": response_row.machine.machine_unique_id,
                "submitted_at": response_row.submitted_at.strftime("%d-%m-%Y %H:%M"),
                "submitted_by": response_row.submitted_by,
            },
            "answers": answer_rows,
        }
    )
