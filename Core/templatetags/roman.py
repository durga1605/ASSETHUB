"""Custom template filters for converting integers to Roman numerals in Django templates."""

from django import template

register = template.Library()

ROMANS = {
    1: "i",
    2: "ii",
    3: "iii",
    4: "iv",
    5: "v",
    6: "vi",
    7: "vii",
    8: "viii",
    9: "ix",
    10: "x",
}


@register.filter
def roman(value):
    """Convert an integer to a Roman numeral for display in templates."""
    return ROMANS.get(value, value)
