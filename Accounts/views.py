"""Views related to user authentication in the Accounts app."""

import traceback

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from Core.utils.createLog import CreateLog

from .functions.masterCreation import (
    create_department,
    create_designation,
    create_division,
    create_grade,
    create_plant,
    create_section,
)
from .models import Employee, Role

User = get_user_model()


# pylint: disable=R0801
def AuthSignIn(request):
    """Handles user sign-in authentication."""
    storage = messages.get_messages(request)
    storage.used = True

    next_url = request.GET.get("next")
    default_redirect = "home"  # named URL

    # =========================
    # If already authenticated
    # =========================
    if request.user.is_authenticated:
        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)

        return redirect(default_redirect)

    employee_code = False

    if request.method == "POST":
        try:
            employee_code = request.POST["username"]
            password = request.POST["password"]

            # Step 1: Token generation
            loginApi = settings.LOGINAPI
            response = requests.post(
                loginApi, json={"apitype": "accesstoken"}, timeout=10
            )

            if response.status_code != 200:
                messages.error(request, "AMS Api Failed")
                CreateLog(request, 1, f"AMS Api failed for {employee_code}")
                return render(request, "auth_signin.html")

            api_data = response.json()
            token = api_data["token"]

            # Step 2: Authentication with token
            auth_json = {
                "apitype": "login",
                "username": employee_code,
                "password": password,
                "token": token,
            }
            auth_status = requests.post(loginApi, json=auth_json, timeout=10).json()

            if auth_status["result"]:
                # Step 3: Extract user data
                user_data = {
                    "employeename": auth_status["employeename"],
                    "gender": auth_status["gender"],
                    "employee_doj": auth_status["employee_doj"],
                    "employee_dob": auth_status["employee_dob"],
                    "approver_id": auth_status["approver_id"],
                    "departmentcode": auth_status["departmentcode"],
                    "departmentname": auth_status["departmentname"],
                    "designationcode": auth_status["designationcode"],
                    "designationname": auth_status["designationname"],
                    "locationcode": auth_status["locationcode"],
                    "locationname": auth_status["locationname"],
                    "division_code": auth_status["division_code"],
                    "division_name": auth_status["division_name"],
                    "grade_code": auth_status["grade_code"],
                    "grade_name": auth_status["grade_name"],
                    "section_code": auth_status["section_code"],
                    "section_name": auth_status["section_name"],
                    "mobile": auth_status["mobile"],
                    "email_id": auth_status["email_id"],
                }

                # Step 4: Create related objects (plant, department, etc.)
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

                # Step 5: Ensure Django user exists
                user, created = User.objects.get_or_create(
                    username=employee_code,
                    defaults={"first_name": user_data["employeename"]},
                )
                if created:
                    user.set_unusable_password()
                    user.save()

                # Step 6: Ensure Employee exists
                AssetUser = Employee.objects.filter(employee_code=user).first()
                if not AssetUser:
                    AssetUser = Employee.objects.create(
                        employee_code=user,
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
                else:
                    # Update Employee data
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
                        "dob": timezone.datetime.strptime(
                            user_data["employee_dob"], "%Y-%m-%d"
                        ),
                    }

                    for field, value in fields_to_update.items():
                        if getattr(AssetUser, field) != value:
                            setattr(AssetUser, field, value)
                    AssetUser.save()

                # Step 7: Login & redirect
                login(request, user)
                CreateLog(request, 0, "Logged On")

                if AssetUser.role.role_id == "2":
                    if next_url and url_has_allowed_host_and_scheme(
                        url=next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        redirect_url = next_url
                    else:
                        redirect_url = "select_plant"
                else:
                    if next_url and url_has_allowed_host_and_scheme(
                        url=next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        redirect_url = next_url
                    else:
                        redirect_url = "home"

                response = redirect(redirect_url)

                response.set_cookie(
                    "prev_AssetUser",
                    employee_code,
                    max_age=60 * 60 * 60,
                    secure=True,
                    httponly=True,
                    samesite="Lax",
                )

                return response

            if auth_status.get("message") == "Access Denied":
                messages.error(request, "Too Many Attempts. Try Again Later")
            else:
                messages.error(request, "Invalid username or password")

        except Exception:
            CreateLog(request, 2, traceback.format_exc())
            messages.error(request, "Something Went Wrong")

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
