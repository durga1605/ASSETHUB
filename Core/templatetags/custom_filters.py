"""Custom template filters for the Core application."""

from django import template

register = template.Library()


@register.filter(name="my_upper")
def my_upper(value):
    """Convert a string to uppercase."""
    return value.upper()


@register.filter(name="in_list")
def in_list(value, arg):
    """Check if value is present in a comma-separated string arg."""
    return value in arg.split(",")
