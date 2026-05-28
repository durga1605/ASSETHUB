"""Centralized auditlog auto-registration for project models."""

from django.apps import apps
from django.db import models as dj_models
from django.contrib.auth import get_user_model
from auditlog.registry import auditlog

User = get_user_model()

EXCLUDED_APPS = {
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
}

EXCLUDED_MODELS = {
    "LogEntry",
    "Logs",
    "MobileLogs",
}

MODEL_AUDIT_CONFIG = {}


def get_m2m_fields(model):
    """Return all ManyToMany field names declared on model."""
    return {
        field.name
        for field in model._meta.get_fields()
        if isinstance(field, dj_models.ManyToManyField)
    }


def safe_register_model(model):
    """Register one model in auditlog with safe guards and config."""
    if model._meta.abstract:
        return

    if model.__name__ in EXCLUDED_MODELS:
        return

    if auditlog.contains(model):
        return

    config = MODEL_AUDIT_CONFIG.get(model.__name__, {})

    m2m_fields = config.get("m2m_fields", get_m2m_fields(model))
    exclude_fields = config.get("exclude_fields")

    kwargs = {"serialize_data": True}

    if m2m_fields:
        kwargs["m2m_fields"] = m2m_fields

    if exclude_fields:
        kwargs["exclude_fields"] = exclude_fields

    auditlog.register(model, **kwargs)


def register_all_models():
    """Register all project models except explicitly excluded apps/models."""
    for app_config in apps.get_app_configs():
        if app_config.name in EXCLUDED_APPS:
            continue

        for model in app_config.get_models():
            safe_register_model(model)


def register_user():
    """Register auth user model with password excluded."""
    if auditlog.contains(User):
        return

    auditlog.register(
        User,
        serialize_data=True,
        exclude_fields={"password"},
    )


register_all_models()
register_user()
