from django.shortcuts import render
from django.conf import settings
import requests


def test(request):

    url = "https://devmailhub.lgbportal.co.in/api/mail/"

    print(settings.MAIL_TOKEN)

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    print(headers)

    body = {
        "to": ["n.naveenkumar@lgb.co.in"],
        "subject": "Test Mail",
        "body": "Hi this is from Test Mail",
        "display_name": "Plant Asset",
    }

    res = requests.post(url=url, headers=headers, json=body)
    print(res.text)

    print(res)

    return render(request, "test.html")
