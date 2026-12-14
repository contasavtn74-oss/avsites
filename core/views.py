"""Páginas institucionais: Início, Promoções, Sobre e Contato."""
from datetime import date

from django.core.paginator import Paginator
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
        .prefetch_related("images", "categories")
        .order_by("-in_stock", "-updated_at")[:8]
    )


def promotions_sorted():
    """Promoções ativas: disponíveis primeiro, depois as que terminam antes e as de maior desconto."""
    perfumes = list(Perfume.objects.visible().on_sale().select_related("brand").prefetch_related("images", "categories"))
    far_future = date.max
    perfumes.sort(key=lambda p: (not p.in_stock, p.promo_until or far_future, -p.discount_percent, p.name))
    return perfumes


def home(request):
    return render(
        request,
        "core/home.html",
        {
            "banners": Banner.objects.filter(is_active=True),
            "launches": _showcase(is_new=True),
            "bestsellers": _showcase(is_bestseller=True),
            "promotions": promotions_sorted()[:4],
            "categories": Category.objects.all(),
        },
    )


def promotions(request):
    """Página Promoções: todos os perfumes com promoção ativa."""
    perfumes = promotions_sorted()
    page = Paginator(perfumes, 12).get_page(request.GET.get("pagina"))
    best = max((p.discount_percent for p in perfumes), default=0)
    return render(request, "core/promotions.html", {
        "page_obj": page,
        "perfumes": page.object_list,
        "total": len(perfumes),
        "best_discount": best,
        "show_savings": True,
    })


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
