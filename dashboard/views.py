"""
Painel administrativo da Select Perfumes.

Somente usuários da equipe (is_staff) acessam. A URL é secreta e definida
na variável ADMIN_URL. Todas as ações que alteram dados usam POST + CSRF.
"""
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.db.models import ProtectedError, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST

from catalog.models import Brand, Category, Perfume, PerfumeImage
from core.models import Banner, SiteConfig

from .decorators import client_ip, owner_required
from .forms import (BannerForm, BrandForm, CategoryForm, LoginForm, PerfumeForm, SiteConfigForm,
                    promo_from_percent)
from .models import LoginAttempt


# ------------------------------------------------------------------
# Login / logout
# ------------------------------------------------------------------
@never_cache
@csrf_protect
def login_view(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard:index")

    ip = client_ip(request)
    locked = LoginAttempt.is_locked(ip)
    form = LoginForm(request, data=request.POST or None)

    if request.method == "POST" and not locked:
        if form.is_valid() and form.get_user().is_staff:
            LoginAttempt.register(ip, form.get_user().get_username(), success=True)
            login(request, form.get_user())
            next_url = request.GET.get("next", "")
            if url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
                return redirect(next_url)
            return redirect("dashboard:index")
        LoginAttempt.register(ip, request.POST.get("username", ""), success=False)
        locked = LoginAttempt.is_locked(ip)
        if not locked:
            form.errors.clear()
            form.add_error(None, "Usuário ou senha incorretos.")

    response = render(request, "dashboard/login.html", {"form": form, "locked": locked})
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Você saiu do painel com segurança.")
    return redirect("dashboard:login")


@owner_required
def password_change(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "input"
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Senha alterada com sucesso.")
        return redirect("dashboard:index")
    return render(request, "dashboard/form_page.html", {
        "form": form, "title": "Trocar senha", "submit": "Salvar nova senha", "section": "conta",
    })


# ------------------------------------------------------------------
# Início do painel
# ------------------------------------------------------------------
@owner_required
def index(request):
    perfumes = Perfume.objects.all()
    stats = {
        "total": perfumes.count(),
        "available": perfumes.filter(in_stock=True).count(),
        "sold_out": perfumes.filter(in_stock=False).count(),
        "launches": perfumes.filter(is_new=True).count(),
        "bestsellers": perfumes.filter(is_bestseller=True).count(),
        "on_sale": perfumes.on_sale().count(),
        "brands": Brand.objects.count(),
    }
    recent = perfumes.select_related("brand").prefetch_related("images").order_by("-updated_at")[:6]
    return render(request, "dashboard/index.html", {"stats": stats, "recent": recent, "section": "inicio"})


# ------------------------------------------------------------------
# Perfumes
# ------------------------------------------------------------------
@owner_required
def product_list(request):
    qs = Perfume.objects.select_related("brand").prefetch_related("images").order_by("-updated_at")
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(brand__name__icontains=q))
    filters = {
        "disponiveis": {"in_stock": True},
        "esgotados": {"in_stock": False},
        "lancamentos": {"is_new": True},
        "mais-vendidos": {"is_bestseller": True},
        "ocultos": {"is_active": False},
    }
    if status in filters:
        qs = qs.filter(**filters[status])
    elif status == "promocao":
        qs = qs.on_sale()
    return render(request, "dashboard/product_list.html", {
        "perfumes": qs, "q": q, "status": status, "section": "perfumes",
    })


TOGGLE_FIELDS = {
    "in_stock": ("Disponível", "Esgotado"),
    "is_new": ("Marcado como lançamento", "Removido dos lançamentos"),
    "is_bestseller": ("Marcado como mais vendido", "Removido dos mais vendidos"),
    "is_active": ("Visível no site", "Oculto do site"),
}


@owner_required
@require_POST
def product_toggle(request, pk, field):
    """Liga/desliga com um clique: disponível, lançamento, mais vendido, visível."""
    if field not in TOGGLE_FIELDS:
        raise Http404
    perfume = get_object_or_404(Perfume, pk=pk)
    new_value = not getattr(perfume, field)
    setattr(perfume, field, new_value)
    perfume.save(update_fields=[field, "updated_at"])
    label = TOGGLE_FIELDS[field][0 if new_value else 1]
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse({"ok": True, "value": new_value, "message": f"{perfume.name}: {label}"})
    messages.success(request, f"{perfume.name}: {label}.")
    return redirect(request.POST.get("next") or "dashboard:products")


def _parse_decimal(value):
    try:
        return Decimal(str(value).replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")) \
            if "," in str(value) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None


@owner_required
@require_POST
def product_promo(request, pk):
    """Coloca ou tira um perfume da promoção direto da lista (sem abrir a edição)."""
    perfume = get_object_or_404(Perfume, pk=pk)
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
        next_url = reverse("dashboard:products")

    if request.POST.get("action") == "remove":
        perfume.promo_price = None
        perfume.promo_until = None
        perfume.save(update_fields=["promo_price", "promo_until", "updated_at"])
        messages.success(request, f"“{perfume.name}” saiu da promoção. Preço normal: R$ {perfume.price}.".replace(".", ","))
        return redirect(next_url)

    promo = _parse_decimal(request.POST.get("promo_price", "")) if request.POST.get("promo_price") else None
    percent = request.POST.get("discount_percent", "").strip()
    if promo is None and percent.isdigit() and 1 <= int(percent) <= 95:
        promo = promo_from_percent(perfume.price, int(percent))

    until = None
    until_raw = request.POST.get("promo_until", "").strip()
    if until_raw:
        try:
            until = date.fromisoformat(until_raw)
        except ValueError:
            until = False

    if promo is None:
        messages.error(request, "Informe o desconto em % ou o preço promocional.")
    elif not (0 < promo < perfume.price):
        messages.error(request, "O preço promocional precisa ser maior que zero e menor que o preço normal.")
    elif until is False or (until and until < timezone.localdate()):
        messages.error(request, "Escolha uma data de término de hoje em diante.")
    else:
        perfume.promo_price = promo.quantize(Decimal("0.01"))
        perfume.promo_until = until
        perfume.save(update_fields=["promo_price", "promo_until", "updated_at"])
        prazo = f" até {until:%d/%m}" if until else " (sem data de término)"
        messages.success(request, f"“{perfume.name}” em promoção: {perfume.discount_percent}% OFF{prazo}.")
    return redirect(next_url)


def _save_new_images(perfume, files):
    start = perfume.images.count()
    for i, f in enumerate(files):
        PerfumeImage.objects.create(perfume=perfume, image=f, order=start + i)


@owner_required
def product_form(request, pk=None):
    perfume = get_object_or_404(Perfume, pk=pk) if pk else None
    form = PerfumeForm(request.POST or None, request.FILES or None, instance=perfume)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            perfume = form.save()
            # Fotos existentes: remover marcadas / reordenar
            for image in perfume.images.all():
                if request.POST.get(f"delete_image_{image.pk}"):
                    image.delete()
                    continue
                order = request.POST.get(f"order_image_{image.pk}")
                if order and order.isdigit() and int(order) != image.order:
                    image.order = int(order)
                    image.save(update_fields=["order"])
            _save_new_images(perfume, form.cleaned_data.get("new_images") or [])
        messages.success(request, f"“{perfume.name}” salvo com sucesso.")
        if "save_add" in request.POST:
            return redirect("dashboard:product_add")
        return redirect("dashboard:product_edit", pk=perfume.pk)

    return render(request, "dashboard/product_form.html", {
        "form": form,
        "perfume": perfume,
        "images": perfume.images.all() if perfume else [],
        "section": "perfumes",
    })


@owner_required
def product_delete(request, pk):
    perfume = get_object_or_404(Perfume, pk=pk)
    if request.method == "POST":
        name = perfume.name
        for image in perfume.images.all():
            image.delete()  # apaga também os arquivos
        perfume.delete()
        messages.success(request, f"“{name}” foi removido.")
        return redirect("dashboard:products")
    return render(request, "dashboard/confirm_delete.html", {
        "object": perfume, "kind": "perfume", "cancel_url": reverse("dashboard:products"),
        "section": "perfumes",
    })


@owner_required
@require_POST
def image_make_main(request, pk):
    image = get_object_or_404(PerfumeImage, pk=pk)
    others = image.perfume.images.exclude(pk=image.pk)
    image.order = 0
    image.save(update_fields=["order"])
    for i, other in enumerate(others, start=1):
        other.order = i
        other.save(update_fields=["order"])
    messages.success(request, "Foto principal atualizada.")
    return redirect("dashboard:product_edit", pk=image.perfume_id)


# ------------------------------------------------------------------
# Categorias, marcas e banners (cadastro simples reaproveitável)
# ------------------------------------------------------------------
CRUD = {
    "categorias": {
        "model": Category, "form": CategoryForm, "title": "Categorias", "singular": "categoria",
        "template": "dashboard/simple_list.html",
    },
    "marcas": {
        "model": Brand, "form": BrandForm, "title": "Marcas", "singular": "marca",
        "template": "dashboard/simple_list.html",
    },
    "banners": {
        "model": Banner, "form": BannerForm, "title": "Banners da página inicial", "singular": "banner",
        "template": "dashboard/banner_list.html",
    },
}


def _crud(kind):
    if kind not in CRUD:
        raise Http404
    return CRUD[kind]


@owner_required
def crud_list(request, kind):
    cfg = _crud(kind)
    form = cfg["form"](request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        messages.success(request, f"{cfg['singular'].capitalize()} “{obj}” cadastrada(o).")
        return redirect("dashboard:crud_list", kind=kind)
    objects = cfg["model"].objects.all()
    if kind in ("categorias", "marcas"):
        from django.db.models import Count
        objects = objects.annotate(total=Count("perfumes"))
    return render(request, cfg["template"], {
        "objects": objects, "form": form, "kind": kind, "cfg": cfg, "section": kind,
    })


@owner_required
def crud_edit(request, kind, pk):
    cfg = _crud(kind)
    obj = get_object_or_404(cfg["model"], pk=pk)
    form = cfg["form"](request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Alterações salvas.")
        return redirect("dashboard:crud_list", kind=kind)
    return render(request, "dashboard/form_page.html", {
        "form": form, "title": f"Editar {cfg['singular']}", "submit": "Salvar alterações",
        "back_url": reverse("dashboard:crud_list", args=[kind]), "section": kind, "object": obj,
    })


@owner_required
def crud_delete(request, kind, pk):
    cfg = _crud(kind)
    obj = get_object_or_404(cfg["model"], pk=pk)
    back = reverse("dashboard:crud_list", args=[kind])
    if request.method == "POST":
        try:
            obj.delete()
            messages.success(request, f"“{obj}” foi removido(a).")
        except ProtectedError:
            messages.error(request, f"Não é possível remover “{obj}”: existem perfumes usando esta {cfg['singular']}.")
        return redirect(back)
    return render(request, "dashboard/confirm_delete.html", {
        "object": obj, "kind": cfg["singular"], "cancel_url": back, "section": kind,
    })


# ------------------------------------------------------------------
# Configurações da loja
# ------------------------------------------------------------------
@owner_required
def site_settings(request):
    config = SiteConfig.load()
    form = SiteConfigForm(request.POST or None, request.FILES or None, instance=config)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Configurações da loja atualizadas.")
        return redirect("dashboard:settings")
    return render(request, "dashboard/form_page.html", {
        "form": form, "title": "Configurações da loja", "submit": "Salvar configurações",
        "section": "config", "multipart": True,
    })
