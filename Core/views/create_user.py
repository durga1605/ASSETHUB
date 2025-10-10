"""CreateUser module for user creation and management views in Shopfloor settings app."""

import json
import traceback
import requests
from decouple import config
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.contrib.auth import logout

from django.views.decorators.http import require_POST
from rest_framework import status

from Accounts.functions.masterCreation import get_or_create_user
from Accounts.models import Department, Employee, Plant, Role
from ..models import AssetLogs


@login_required(login_url="login")
def UserCreation(request):
    """Handle user creation via POST request."""

    if request.method == "POST":
        try:
            employeeCode_first = request.POST["employeeCode"]
            role = request.POST["role"]
            add_user = get_or_create_user(
                request, employeeCode_first.split("(")[-1].split(")")[0], role
            )
            AssetLogs.log(request, 0, f" Creating a User for {add_user}")
            return JsonResponse(
                data={"user_created": False, "message": "User created successfully"},
                status=status.HTTP_200_OK,
                safe=False,
            )
        except (KeyError, ValueError, TypeError) as e:
            AssetLogs.log(request, 2, traceback.format_exc())
            return JsonResponse(
                data={"user_created": False, "message": f"Error: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
                safe=False,
            )
        except:
            AssetLogs.log(request, 2, traceback.format_exc())
            return JsonResponse(
                data={"user_created": False, "message": "Something Went Wrong"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                safe=False,
            )
    AssetLogs.log(request, 2, "Get Method for 'Creating User'")
    return JsonResponse(
        data={"message": "Method not allowed"},
        status=status.HTTP_405_METHOD_NOT_ALLOWED,
        safe=False,
    )


@login_required(login_url="signin")
def createUser(request):
    """Render the user creation page with context data."""

    employee = Employee.objects.get(employee_code=request.user)

    if employee.role.role_id in ["2"]:

        plants = Plant.objects.all()
        departments = Department.objects.all()
        roles = Role.objects.exclude(role_id="6")
        if employee.role.role_id in ["2"]:
            employee_list = Employee.objects.all()
        else:
            employee_list = Employee.objects.filter(plant=employee.plant)
        roles1 = Role.objects.exclude(role_id="6").values("role_id", "role_name")
        roles_json = json.dumps(list(roles1))

        employee = Employee.objects.get(employee_code=request.user)
        user_role = employee.role.role_id

        context = {
            "user_role": user_role,
            "roles": roles,
            "plants": plants,
            "departments": departments,
            "employees": employee_list,
            "name": "create_user",
            "roles_json": roles_json,
        }
        TemplateName = "Roles/create_user.html"
        return render(request, TemplateName, context)

    AssetLogs.log(request, 1, "Unauthorized Role")
    logout(request)
    return redirect("signin")


@login_required(login_url="login")
def getEmployeeListData(request):
    """Fetch employee list data based on plant and department codes."""

    if request.method == "POST":
        try:
            plant_code = request.POST["plant_code"]
            dept_code = request.POST["dept_code"]
            response = requests.post(config("EmployeeSeachListToken"), timeout=10)
            api_data = response.json()
            token = api_data["token"]
            auth_json = {"department_code": dept_code, "location_code": plant_code}
            headers = {"Authorization": f"Bearer {token}"}
            auth_status = requests.post(
                config("EmployeeSearchList"),
                json=auth_json,
                headers=headers,
                timeout=10,
            )
            empListJson = {}
            try:
                for emp in auth_status.json()["Employeelist"]:
                    empListJson[str(emp["emp_no"]).strip()] = {
                        "code": str(emp["emp_no"]).strip(),
                        "name": str(emp["emp_name"]).strip(),
                        "gender": str(emp["gender"]).strip(),
                        # "status": str(emp["employee_active_status"]).strip(),
                        # "doj": str(emp["employee_doj"]).strip(),
                        # "dob": str(emp["employee_dob"]).strip(),
                        # "app_id": str(emp["approver_id"]).strip(),
                        # "plant_code": str(emp["loc_code"]).strip(),
                        # "plant_name": str(emp["loc_name"]).strip(),
                        # "dept_code": str(emp["dept_code"]).strip(),
                        # "dept_name": str(emp["dept_name"]).strip(),
                        "des_code": str(emp["des_code"]).strip(),
                        "des_name": str(emp["des_name"]).strip(),
                        "div_code": str(emp["div_code"]).strip(),
                        "div_name": str(emp["div_name"]).strip(),
                        "grade_code": str(emp["grade_code"]).strip(),
                        "grade_name": str(emp["grade_name"]).strip(),
                        "sec_code": str(emp["sec_code"]).strip(),
                        "sec_name": str(emp["sec_name"]).strip(),
                        # "mobile": str(emp["mobile"]).strip().split(",")[0],
                        # "email_id": str(emp["email_id"]).strip(),
                    }
            except (KeyError, ValueError, TypeError) as e:
                AssetLogs.log(request, 2, traceback.format_exc())
                return JsonResponse(
                    data=str(e), status=status.HTTP_404_NOT_FOUND, safe=False
                )
            return JsonResponse(data=empListJson, status=status.HTTP_200_OK)
        except (KeyError, ValueError, TypeError) as e:
            AssetLogs.log(request, 2, traceback.format_exc())
            return JsonResponse(
                data=str(e), status=status.HTTP_400_BAD_REQUEST, safe=False
            )
        except requests.RequestException as e:
            AssetLogs.log(request, 2, traceback.format_exc())
            return JsonResponse(
                data=str(e), status=status.HTTP_503_SERVICE_UNAVAILABLE, safe=False
            )
        except:
            AssetLogs.log(request, 2, traceback.format_exc())
            return JsonResponse(
                data="Something Went Wrong",
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                safe=False,
            )
    AssetLogs.log(request, 2, "Get Method for 'Fetching Employee List'")
    return JsonResponse(data="", status=status.HTTP_405_METHOD_NOT_ALLOWED, safe=False)


@require_POST
def change_employee_role(request):
    """Change the role of an employee based on provided employee_id and role_id."""

    employee_id = request.POST.get("employee_id")
    role_id = request.POST.get("role_id")
    try:
        employee = Employee.objects.get(employee_id=employee_id)
        role = Role.objects.get(role_id=role_id)
        employee.role = role
        employee.save()
        return JsonResponse({"success": True})
    except Employee.DoesNotExist:
        return JsonResponse({"success": False, "error": "Employee not found"})
    except Role.DoesNotExist:
        return JsonResponse({"success": False, "error": "Role not found"})
    except (KeyError, ValueError, TypeError) as e:
        return JsonResponse({"success": False, "error": str(e)})
    except:
        AssetLogs.log(request, 1, traceback.format_exc())
        return JsonResponse({"success": False, "error": "Something Went Wrong"})
