from django import template
from django.conf import settings

register = template.Library()


@register.filter
def money(value):
    try:
        return f"{settings.SHOP['currency_symbol']}{float(value):,.2f}"
    except (TypeError, ValueError):
        return value


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """Rebuild the current query string with some keys changed:  ?{% qs page=2 %}"""
    q = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            q.pop(k, None)
        else:
            q[k] = v
    return q.urlencode()


@register.filter
def times(n):
    return range(int(n))
