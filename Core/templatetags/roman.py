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
    return ROMANS.get(value, value)
