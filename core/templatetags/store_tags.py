"""Filtros de template usados no site."""
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def brl(value):
    """Formata um número como moeda brasileira: 1234.5 -> R$ 1.234,50"""
    try:
        value = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return ""
    inteiro, centavos = f"{value:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


@register.simple_tag(takes_context=True)
def absolute(context, url):
    """Gera uma URL absoluta (usada no Open Graph)."""
    if not url:
        return ""
    if url.startswith("http"):
        return url
    request = context.get("request")
    if request is not None:
        return request.build_absolute_uri(url)
    from django.conf import settings
    return settings.SITE_URL + url


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    """Mantém os filtros atuais na URL trocando apenas alguns parâmetros."""
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()
