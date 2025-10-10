"""Provides a custom template filter to access dictionary values in Django templates."""

from django import template

register = template.Library()


@register.filter
def get(dictionary, key):
    """Get value from dictionary by key, or empty string if not found."""
    return dictionary.get(key, "")


@register.filter
def get_item(dictionary, key):
    """Get value from dictionary by key, or None if not found or not a dict."""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None
