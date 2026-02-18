"""Django settings for the Asset Management project."""

import sys
import os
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


DATE_FORMAT = "d/m/Y"
SHORT_DATE_FORMAT = "d/m/Y"
USE_L10N = False

INSTALLED_APPS = [
    "csp",
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "" "django.contrib.staticfiles",
    "Accounts",
    "Core",
    "single_session",
    "rest_framework",
    "django_crontab",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    # "csp.middleware.CSPMiddleware",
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
                "Core.context_processors.allowed_menus",
            ],
        },
    },
]

WSGI_APPLICATION = "Asset.wsgi.application"

RPT_API_BASE_URL = config("RPT_API_BASE_URL")
RPT_API_TOKEN = config("RPT_API_TOKEN")
MAIL_TOKEN = config("MAIL_TOKEN")

X_FRAME_OPTIONS = "SAMEORIGIN"

DATABASES = {
    "default": {
        "ENGINE": config("DATABASE_ENGINE"),
        "NAME": config("DATABASE_NAME"),
        "USER": config("DATABASE_USER"),
        "PASSWORD": config("DATABASE_PASSWORD"),
        "HOST": config("DATABASE_HOST"),
        "PORT": config("DATABASE_PORT"),
        "sslmode": "require",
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


SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_SAVE_EVERY_REQUEST = True

SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_IDLE_TIMEOUT = 14400

LOGOUT_REDIRECT_URL = "/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SINGLE_USER_SESSION = False
LOGOUT_ALL_SESSIONS = True

DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024


WELCOMEAPI = config("WELCOMEAPI")
LOGINAPI = config("APILOGIN")
EmployeeSearchList = config("EmployeeSearchList")


CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "base-uri": ["'self'"],
        "connect-src": ["'self'"],
        "default-src": ["'self'"],
        "frame-src": ["'self'"],
        "img-src": ["'self'", "data:"],
        "object-src": ["'none'"],
        "script-src": ["'self'"],
        "style-src": ["'self'"],
    }
}


JAZZMIN_UI_TWEAKS = {
    "navbar_fixed": True,
    "sidebar_fixed": True,
    "theme": "lumen",
    "brand_colour": "navbar-dark",
    "accent": "accent-lightblue",
    "navbar": "navbar-dark",
    "sidebar": "sidebar-dark-primary",
    "theme_switcher": True,
}

JAZZMIN_SETTINGS = {
    "site_title": "AssetHub",
    "site_header": " AssetHub Admin",
    "site_brand": "AssetHub",
    "welcome_sign": "Welcome to Asset Admin",
    "site_logo": "assets/img/LGB_Logo.png",
    "site_logo_classes": "img-circle",
    "custom_css": "External_files/css/jazzmin.css",
    "default_icon_parents": "fa-solid fa-bars-staggered",
    "default_icon_children": "fa-solid fa-bars-staggered",
    "topmenu_links": [
        {"name": "Home", "url": "admin:index", "permissions": ["auth.view_user"]},
    ],
    "icons": {
        "auth": "fas fa-users",
        "yourapp.ModelName": "fas fa-cogs",
    },
}

SITE_URL = "http://10.17.19.44:8027"


CRONJOBS = [
    ("0 6 * * *", "django.core.management.call_command", ["mails"]),
    (
        "0 6 * * 1",
        "django.core.management.call_command",
        ["weekly_mails"],
    ),
    ("0 6 * * *", "django.core.management.call_command", ["send_emails_instcalib"]),
    (
        "0 6 * * 1",
        "django.core.management.call_command",
        ["send_emails_weeklycompleted_instcalib"],
    ),
]

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "10.17.19.50"
EMAIL_PORT = 25
EMAIL_USE_TLS = False
EMAIL_USE_SSL = False

SENDER_NAME = "Asset Hub"
SENDER_EMAIL = "alert@lgb.co.in"
DEFAULT_FROM_EMAIL = f"{SENDER_NAME} <{SENDER_EMAIL}>"

if not DEBUG:
    SECURE_HSTS_MAX_AGE = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Strict"
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_HTTPONLY = True
    CSRF_COOKIE_SAMESITE = "Strict"
    SECURE_SSL_REDIRECT = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin"
    SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
    RL_KEY = "header:x-real-ip"
    X_XSS_PROTECTION = "1; mode=block"

    SECURE_CROSS_ORIGIN_RESOURCE_POLICY = "same-origin"
    SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
