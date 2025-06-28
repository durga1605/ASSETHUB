"""Provides a custom template filter to access dictionary values in Django templates."""

from django import template

register = template.Library()


@register.filter
def get(dictionary, key):
    """Return dictionary value for given key or empty string if missing."""
    return dictionary.get(key, "")
