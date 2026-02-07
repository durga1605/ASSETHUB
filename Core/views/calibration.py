"""Views for calibration tool management and calibration records."""

from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee
from ..models import CalibrationTool, ToolCalibration, AssetLogs


@login_required(login_url="signin")
def tool_list(request):
    """Display the list of calibration tools."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        tools = CalibrationTool.objects.all()
        return render(
            request,
            "calibration/tool_list.html",
            {"tools": tools, "page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def get_tool_info(request):
    """Return tool info and last calibration date as JSON."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        tool_id = request.GET.get("tool_id")
        try:
            tool = CalibrationTool.objects.get(tool_id=tool_id)
            last_calibration = (
                ToolCalibration.objects.filter(tool=tool)
                .order_by("-calibration_date")
                .first()
            )

            return JsonResponse(
                {
                    "exists": True,
                    "purchase_date": tool.purchase_date.strftime("%Y-%m-%d"),
                    "last_calibration_date": (
                        last_calibration.calibration_date.strftime("%Y-%m-%d")
                        if last_calibration
                        else ""
                    ),
                    "actual_calibration_date": (
                        tool.actual_calibration_date.strftime("%Y-%m-%d")
                        if tool.actual_calibration_date
                        else ""
                    ),
                }
            )
        except CalibrationTool.DoesNotExist:
            return JsonResponse({"exists": False})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
@csrf_exempt
def add_tool(request):
    """Add a new calibration tool."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if request.method == "POST":
            tool_id = request.POST.get("tool_id")

            if CalibrationTool.objects.filter(tool_id=tool_id).exists():
                messages.error(request, f"Tool ID '{tool_id}' already exists.")
                return redirect("add_tool")

            # Create the tool
            CalibrationTool.objects.create(
                tool_name=request.POST.get("tool_name"),
                tool_id=tool_id,
                purchase_date=request.POST.get("purchase_date"),
                calibration_frequency=request.POST.get("calibration_frequency"),
                calibration_unit=request.POST.get("calibration_unit"),
                next_calibration_date=request.POST.get("calibration_date"),
            )
            return redirect("tool_list")
        return render(
            request,
            "calibration/add_tool_calibration.html",
            {"page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def view_tool(request, tool_id):
    """View details of a specific calibration tool and its latest calibration."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)
    latest_calibration = (
        ToolCalibration.objects.filter(tool=tool).order_by("-calibration_date").first()
    )
    return render(
        request,
        "calibration/view_tool.html",
        {
            "tool": tool,
            "calibration": latest_calibration,
            "page_title": "Instrument Calibration",
        },
    )


@login_required(login_url="signin")
def edit_tool(request, tool_id):
    """Edit an existing calibration tool."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        tool = get_object_or_404(CalibrationTool, id=tool_id)

        if request.method == "POST":
            tool.tool_name = request.POST.get("tool_name")
            tool.tool_id = request.POST.get("tool_id")

            # Safely parse purchase date from string to date object
            purchase_date_str = request.POST.get("purchase_date")
            tool.purchase_date = datetime.strptime(purchase_date_str, "%Y-%m-%d").date()

            tool.calibration_frequency = int(request.POST.get("calibration_frequency"))
            tool.calibration_unit = request.POST.get("calibration_unit")

            # Save the auto-calculated calibration date from form (readonly field)
            calibration_date_str = request.POST.get("calibration_date")
            if calibration_date_str:
                tool.calibration_date = datetime.strptime(
                    calibration_date_str, "%Y-%m-%d"
                ).date()
            else:
                tool.calibration_date = None

            # Calculate and set the next calibration date again (if needed)
            freq = tool.calibration_frequency
            unit = tool.calibration_unit
            if unit == "days":
                tool.next_calibration_date = tool.purchase_date + timedelta(days=freq)
            elif unit == "months":
                tool.next_calibration_date = tool.purchase_date + relativedelta(
                    months=freq
                )
            elif unit == "years":
                tool.next_calibration_date = tool.purchase_date + relativedelta(
                    years=freq
                )
            else:
                tool.next_calibration_date = None

            tool.save()
            return redirect("tool_list")

        return render(
            request,
            "calibration/edit_tool.html",
            {"tool": tool, "page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def delete_tool(request, tool_id):
    """Delete a calibration tool."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)
    tool.delete()
    return redirect("tool_list")


@login_required(login_url="signin")
def add_calibration_detail(request, tool_id):
    """Add or view calibration details for a specific tool."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        tool = get_object_or_404(CalibrationTool, id=tool_id)

        if request.method == "POST":
            calibrated_by = request.POST["calibrated_by"]
            calibration_date = request.POST.get("calibration_date")
            next_date = request.POST["next_calibration_date"]
            location = request.POST["location"]
            remarks = request.POST.get("remarks", "")
            image = request.FILES.get("calibration_image", None)

            ToolCalibration.objects.create(
                tool=tool,
                calibrated_by=calibrated_by,
                calibration_date=calibration_date,
                next_calibration_date=next_date,
                location=location,
                remarks=remarks,
                image=image,
            )

            # ✅ Update the actual_calibration_date in the tool
            tool.actual_calibration_date = calibration_date
            tool.save(update_fields=["actual_calibration_date"])

            return redirect("add_calibration", tool_id=tool.id)

        calibrations = ToolCalibration.objects.filter(tool=tool).order_by("-created_at")
        return render(
            request,
            "calibration/calibrationdetails.html",
            {"tool": tool, "calibrations": calibrations},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def get_calibration_frequency(request):
    """Return calibration frequency and unit for a tool as JSON."""
    tool_id = request.GET.get("tool_id")
    try:
        tool = CalibrationTool.objects.get(tool_id=tool_id)
        return JsonResponse(
            {"frequency": tool.calibration_frequency, "unit": tool.calibration_unit}
        )
    except CalibrationTool.DoesNotExist:
        return JsonResponse({"error": "Tool not found"}, status=404)


def delete_calibration(request, cal_id):
    """Delete a calibration record."""
    cal = get_object_or_404(ToolCalibration, id=cal_id)
    cal.delete()
    return redirect(
        "add_calibration", tool_id=cal.tool.id
    )  # or wherever you're returning to
