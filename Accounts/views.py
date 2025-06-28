"""Views related to user authentication in the Accounts app."""

import traceback
import requests

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.utils import timezone

from Core.utils.createLog import CreateLog

from .models import Employee, Role
from .functions.masterCreation import (
    create_plant,
    create_section,
    create_grade,
    create_department,
    create_designation,
    create_division,
)

User = get_user_model()


# pylint: disable=R0801
def AuthSignIn(request):
    """Handles user sign-in authentication."""
    storage = messages.get_messages(request)
    storage.used = True

    if request.user.is_authenticated:
        return redirect(request.GET.get("next", "index"))

    employee_code = None

    if request.method == "POST":
        try:
            employee_code = request.POST["username"]
            password = request.POST["password"]

            loginApi = settings.LOGINAPI
            response = requests.post(
                loginApi, json={"apitype": "accesstoken"}, timeout=10
            )

            if response.status_code != 200:
                messages.error(request, "AMS Api Failed")
                CreateLog(request, 1, f"AMS API failed for {employee_code}")
                return render(request, "auth/login.html")

            token = response.json().get("token")

            auth_json = {
                "apitype": "login",
                "username": employee_code,
                "password": password,
                "token": token,
            }

            auth_datas = requests.post(loginApi, json=auth_json, timeout=10).json()

            if auth_datas.get("result"):
                user_data = {
                    "employeename": auth_datas["employeename"],
                    "gender": auth_datas["gender"],
                    "employee_doj": auth_datas["employee_doj"],
                    "employee_dob": auth_datas["employee_dob"],
                    "approver_id": auth_datas["approver_id"],
                    "departmentcode": auth_datas["departmentcode"],
                    "departmentname": auth_datas["departmentname"],
                    "designationcode": auth_datas["designationcode"],
                    "designationname": auth_datas["designationname"],
                    "locationcode": auth_datas["locationcode"],
                    "locationname": auth_datas["locationname"],
                    "division_code": auth_datas["division_code"],
                    "division_name": auth_datas["division_name"],
                    "grade_code": auth_datas["grade_code"],
                    "grade_name": auth_datas["grade_name"],
                    "section_code": auth_datas["section_code"],
                    "section_name": auth_datas["section_name"],
                    "mobile": auth_datas["mobile"],
                    "email_id": auth_datas["email_id"],
                }

                plant = (
                    create_plant(user_data["locationcode"], user_data["locationname"])
                    if user_data["locationcode"]
                    else None
                )
                department = (
                    create_department(
                        user_data["departmentcode"], user_data["departmentname"]
                    )
                    if user_data["departmentcode"]
                    else None
                )
                division = (
                    create_division(
                        user_data["division_code"], user_data["division_name"]
                    )
                    if user_data["division_code"]
                    else None
                )
                designation = (
                    create_designation(
                        user_data["designationcode"], user_data["designationname"]
                    )
                    if user_data["designationcode"]
                    else None
                )
                grade = (
                    create_grade(user_data["grade_code"], user_data["grade_name"])
                    if user_data["grade_code"]
                    else None
                )
                section = (
                    create_section(user_data["section_code"], user_data["section_name"])
                    if user_data["section_code"]
                    else None
                )

                if User.objects.filter(username=employee_code).exists():
                    user = User.objects.get(username=employee_code)
                    login(request, user)

                    try:
                        amsUser = Employee.objects.get(employee_code=user)
                    except Employee.DoesNotExist:
                        amsUser = None

                    if amsUser:
                        fields_to_update = {
                            "plant": plant,
                            "department": department,
                            "division": division,
                            "designation": designation,
                            "grade": grade,
                            "section": section,
                            "employee_name": user_data["employeename"],
                            "gender": user_data["gender"],
                            "doj": (
                                timezone.datetime.strptime(
                                    user_data["employee_doj"], "%Y-%m-%d"
                                )
                                if user_data["employee_doj"]
                                else None
                            ),
                            "dob": (
                                timezone.datetime.strptime(
                                    user_data["employee_dob"], "%Y-%m-%d"
                                )
                                if user_data["employee_dob"]
                                else None
                            ),
                        }
                        for field, value in fields_to_update.items():
                            if getattr(amsUser, field) != value:
                                setattr(amsUser, field, value)
                        amsUser.save()

                    CreateLog(request, 0, "Logged On")
                    response = redirect(request.GET.get("next", "index"))
                    response.set_cookie(
                        "prev_amsUser", employee_code, max_age=60 * 60 * 60
                    )
                    return response

                dj_user = User.objects.create(
                    username=employee_code, first_name=user_data["employeename"]
                )
                dj_user.set_unusable_password()
                dj_user.save()

                amsUser = Employee.objects.create(
                    employee_code=dj_user,
                    employee_name=user_data["employeename"],
                    role=Role.objects.get(role_id="1"),
                    plant=plant,
                    department=department,
                    division=division,
                    designation=designation,
                    grade=grade,
                    section=section,
                    gender=user_data["gender"] or None,
                    mobile=user_data["mobile"] or None,
                    email=(
                        str(user_data["email_id"]).lower()
                        if user_data["email_id"]
                        else None
                    ),
                    dob=(
                        timezone.datetime.strptime(
                            user_data["employee_dob"], "%Y-%m-%d"
                        )
                        if user_data["employee_dob"]
                        else None
                    ),
                    doj=(
                        timezone.datetime.strptime(
                            user_data["employee_doj"], "%Y-%m-%d"
                        )
                        if user_data["employee_doj"]
                        else None
                    ),
                )

                login(request, dj_user)
                CreateLog(request, 0, "Logged On")
                response = redirect(request.GET.get("next", "index"))
                response.set_cookie("prev_amsUser", employee_code, max_age=60 * 60 * 60)
                return response

            if auth_datas.get("message") == "Access Denied":
                messages.error(request, "Too Many Attempts. Try Again Later")

            messages.error(request, "Invalid username or password")

        except:
            CreateLog(request, 2, traceback.format_exc())
            messages.error(request, "Something went wrong")

    return render(
        request,
        "auth/logintemplate.html",
        {
            "employee_code": employee_code or request.COOKIES.get("prev_amsUser"),
        },
    )


def SignOut(request):
    """Logs out the user and redirects to the sign-in page."""
    CreateLog(request, 0, "Logged Off")
    logout(request)
    return redirect("signin")
