"""Páginas institucionais: Início, Sobre e Contato."""
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET

from catalog.models import Category, Perfume

from .models import Banner


def _showcase(**filters):
    return (
        Perfume.objects.visible()
        .filter(**filters)
        .select_related("brand")
        .prefetch_related("images")
        .order_by("-in_stock", "-updated_at")[:8]
    )


def home(request):
    return render(
        request,
        "core/home.html",
        {
            "banners": Banner.objects.filter(is_active=True),
            "launches": _showcase(is_new=True),
            "bestsellers": _showcase(is_bestseller=True),
            "categories": Category.objects.all(),
        },
    )


def about(request):
    return render(request, "core/about.html")


def contact(request):
    return render(request, "core/contact.html")


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        # O endereço do painel NÃO é listado aqui de propósito (é secreto).
        # As páginas do painel enviam "noindex" para os buscadores.
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


def page_not_found(request, exception=None):
    return render(request, "404.html", status=404)


def server_error(request):
    return render(request, "500.html", status=500)
