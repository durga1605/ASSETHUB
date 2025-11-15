"""Django settings for the Asset Management project."""

import sys
from pathlib import Path
from decouple import config  # type: ignore

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config("SecretKey")

DEBUG = False
DOMAIN = config("DOMAIN")
if sys.argv[1] == "runserver":
    DEBUG = True
    DOMAIN = config("DOMAIN_SERVER")

if DEBUG:
    ALLOWED_HOSTS = ["*"]
else:
    ALLOWED_HOSTS = [config("HOST")]


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "" "django.contrib.staticfiles",
    "Accounts",
    "Core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "Asset.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "Core.context_processors.user_role",
            ],
        },
    },
]

WSGI_APPLICATION = "Asset.wsgi.application"


DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True

STATIC_URL = "/static_files/"
STATIC_ROOT = f"{BASE_DIR}/static_files/"

MEDIA_URL = "/media/"
MEDIA_ROOT = f"{BASE_DIR}/media/"


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


WELCOMEAPI = config("WELCOMEAPI")
LOGINAPI = config("APILOGIN")
EmployeeSearchList = config("EmployeeSearchList")
