"""Views for managing tools."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.contrib.auth import logout
from Accounts.models import Employee

from ..models import AssetLogs, Tool, ToolSet


def tool_create(request):
    """Create new tools from submitted form data."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b"]:
        if request.method == "POST":
            tool_nos = request.POST.getlist("tool_no")
            tool_names = request.POST.getlist("tool_name")
            tool_life_counts = request.POST.getlist("tool_life_count")
            statuses = request.POST.getlist("status")

            for no, name, life_count, status in zip(
                tool_nos, tool_names, tool_life_counts, statuses
            ):
                Tool.objects.create(
                    tool_no=no,
                    tool_name=name,
                    tool_life_count=life_count,
                    status=status,
                )

            messages.success(request, "Tools added successfully!")
            return redirect("list_tools")

        return render(request, "tool Management/addtool.html")
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def list_tool(request):
    """Render a list of all available tools."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b"]:
        tools = Tool.objects.all()
        return render(request, "tool Management/lists_tool.html", {"tools": tools})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def create_toolset(request):
    """Create a new toolset and assign selected tools."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b"]:
        tools = Tool.objects.all()

        if request.method == "POST":
            part_name = request.POST.get("part_name")
            selected_tool_ids = request.POST.getlist("tools")  # ✅ corrected name

            if not selected_tool_ids:
                messages.error(request, "Please select at least one tool.")
                return redirect("create_toolset")

            toolset = ToolSet.objects.create(part_name=part_name)
            toolset.child_tools.set(selected_tool_ids)
            messages.success(request, f"Tool set '{part_name}' saved successfully.")
            return redirect("create_toolset")

        return render(request, "tool Management/toolassembly.html", {"tools": tools})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def toolset_list_view(request):
    toolsets = ToolSet.objects.prefetch_related("child_tools").all()
    return render(request, "tool Management/toolset_list.html", {"toolsets": toolsets})
