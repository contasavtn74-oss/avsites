"""Páginas públicas do catálogo."""
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import Brand, Category, Perfume

# Faixas de preço exibidas no filtro: (código, rótulo, mínimo, máximo)
PRICE_RANGES = [
    ("ate-150", "Até R$ 150", None, Decimal("150")),
    ("150-300", "R$ 150 a R$ 300", Decimal("150"), Decimal("300")),
    ("300-500", "R$ 300 a R$ 500", Decimal("300"), Decimal("500")),
    ("acima-500", "Acima de R$ 500", Decimal("500"), None),
]

ORDERING = {
    "recentes": ("Mais recentes", "-created_at"),
    "menor-preco": ("Menor preço", "final_price"),
    "maior-preco": ("Maior preço", "-final_price"),
    "nome": ("Nome (A–Z)", "name"),
}


def _decimal(value):
    try:
        return Decimal(value.replace(",", ".")) if value else None
    except (InvalidOperation, AttributeError):
        return None


def perfume_list(request):
    qs = (
        Perfume.objects.visible()
        .with_final_price()
        .select_related("brand")
        .prefetch_related("images", "categories")
    )

    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("categoria", "")
    brand_slug = request.GET.get("marca", "")
    price_code = request.GET.get("preco", "")
    min_price = _decimal(request.GET.get("min"))
    max_price = _decimal(request.GET.get("max"))
    order = request.GET.get("ordem", "recentes")

    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(brand__name__icontains=q))

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            qs = qs.filter(categories=active_category)

    active_brand = None
    if brand_slug:
        active_brand = Brand.objects.filter(slug=brand_slug).first()
        if active_brand:
            qs = qs.filter(brand=active_brand)

    for code, _label, low, high in PRICE_RANGES:
        if code == price_code:
            min_price, max_price = low, high
    if min_price is not None:
        qs = qs.filter(final_price__gte=min_price)
    if max_price is not None:
        qs = qs.filter(final_price__lte=max_price)

    qs = qs.order_by(ORDERING.get(order, ORDERING["recentes"])[1], "-in_stock").distinct()

    # Na versão estática (Netlify) todos os perfumes vão numa página só e o navegador filtra
    per_page = 1000 if getattr(settings, "STATIC_EXPORT", False) else 12
    page = Paginator(qs, per_page).get_page(request.GET.get("pagina"))

    context = {
        "page_obj": page,
        "perfumes": page.object_list,
        "categories": Category.objects.all(),
        "brands": Brand.objects.annotate(total=Count("perfumes", filter=Q(perfumes__is_active=True)))
        .filter(total__gt=0),
        "price_ranges": PRICE_RANGES,
        "orderings": [(k, v[0]) for k, v in ORDERING.items()],
        "q": q,
        "active_category": active_category,
        "active_brand": active_brand,
        "price_code": price_code,
        "order": order,
        "has_filters": any([q, active_category, active_brand, price_code, min_price, max_price]),
        "total": page.paginator.count,
        "price_ranges_json": [
            {"code": code, "min": float(low) if low is not None else None, "max": float(high) if high is not None else None}
            for code, _label, low, high in PRICE_RANGES
        ],
    }
    return render(request, "catalog/list.html", context)


def perfume_detail(request, slug):
    perfume = get_object_or_404(
        Perfume.objects.visible().select_related("brand").prefetch_related("images", "categories"),
        slug=slug,
    )
    related = (
        Perfume.objects.visible()
        .filter(Q(brand=perfume.brand) | Q(categories__in=perfume.categories.all()))
        .exclude(pk=perfume.pk)
        .select_related("brand")
        .prefetch_related("images", "categories")
        .distinct()
        .order_by("-in_stock", "-created_at")[:4]
    )
    from core.models import SiteConfig

    config = SiteConfig.load()
    return render(
        request,
        "catalog/detail.html",
        {
            "perfume": perfume,
            "images": perfume.images.all(),
            "related": related,
            "buy_url": perfume.whatsapp_url(config.whatsapp),
        },
    )
