"""Test Page"""

from django.shortcuts import render
from django.conf import settings
import requests


def test(request):
    """Test view to fetch PM breakdown data from SAP API and render it in a template."""

    url = settings.SFQA_BAPI + "/api/v1/call_bapi"

    payload = {
        "bapi": "ZBAPI_EQUIPMENT_DETAILS",
        "Client": settings.SFQA_BAPI_CLIENT,
        "params": {
            "LV_PLANT": "2200",
            "DATE_CHECK": {"FROM_DATE": "20260108", "TO_DATE": "20260310"},
            "LV_FLAG": "D",
        },
    }

    headers = {"Content-Type": "application/json"}

    pm_breakdown = []

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        data = response.json()

        pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])

    except Exception as e:
        print(e)

    return render(request, "test.html", {"pm_breakdown": pm_breakdown})


def test_equipment(request):
    """Test view to fetch equipment list from SAP API and render it in a template."""

    url = settings.SFQA_BAPI + "/api/v1/call_bapi"

    payload = {
        "bapi": "ZBAPI_EQUIPMENT_DETAILS",
        "Client": settings.SFQA_BAPI_CLIENT,
        "params": {"LV_PLANT": "2200", "LV_FLAG": "Q"},
    }

    headers = {"Content-Type": "application/json"}

    equipment_list = []

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=120)
        print("Status Code:", response.status_code)

        if response.status_code == 200:
            data = response.json()
            print("JSON:", data)

            equipment_list = data.get("data", {}).get("EQUIPMENT_LIST", [])

        else:
            print("API Error:", response.text)

    except Exception as e:
        print("Error:", e)

    return render(
        request, "test_equipment_sap.html", {"equipment_list": equipment_list}
    )


def get_equipment_details(request):
    """Test view to fetch equipment details from SAP API and render it in a template."""

    url = settings.SFQA_BAPI + "/api/v1/call_bapi"

    payload = {
        "bapi": "ZBAPI_EQUIPMENT_DETAILS",
        "Client": settings.SFQA_BAPI_CLIENT,
        "params": {"LV_PLANT": "2200", "LV_EQUI": "VM82", "LV_FLAG": "E"},
    }

    headers = {"Content-Type": "application/json"}

    equipment_details = []

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=120)

        print("Status:", response.status_code)

        if response.status_code == 200:
            data = response.json()
            print(data)

            equipment_details = data.get("data", {}).get("PM_EQIPMENT_DET", [])

        else:
            print("SAP API Error:", response.text)

    except Exception as e:
        print("Error calling SAP:", e)

    return render(
        request,
        "test_equip_details.html",
        {"equipment_details": equipment_details},
    )


# def test(request):
#     url = "https://devsfqa.lgbportal.co.in/api/v1/call_bapi"

#     payload = {
#         "bapi": "BAPI_MATERIAL_GET_DETAIL",
#         "params": {
#             "LV_PLANT": "2200",
#             "DATE_CHECK": {"FROM_DATE": "20250801", "TO_DATE": "20250815"},
#             "LV_FLAG": "D",
#         },
#     }

#     headers = {"Content-Type": "application/json"}

#     work_centers = []

#     try:
#         response = requests.post(url, json=payload, headers=headers)
#         data = response.json()

#         pm_breakdown = data.get("data", {}).get("PM_BREAKDOWN", [])

#         work_centers = [item.get("WORK_CENTER") for item in pm_breakdown]

#         print(work_centers)

#     except Exception as e:
#         work_centers = [f"Error: {str(e)}"]

#     return render(request, "test.html", {"work_centers": work_centers})
