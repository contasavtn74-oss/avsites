"""Modelos do catálogo: categorias, marcas, perfumes e fotos."""
from urllib.parse import quote

from django.db import models
from django.db.models import Case, DecimalField, F, Q, When
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from core.images import make_thumbnail, optimize_field


def unique_slug(instance, value: str, field: str = "slug") -> str:
    """Gera um slug único para a URL (ex.: 'sauvage-dior-100ml')."""
    base = slugify(value)[:180] or "item"
    slug, n = base, 2
    model = type(instance)
    while model.objects.filter(**{field: slug}).exclude(pk=instance.pk).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


class Category(models.Model):
    name = models.CharField("nome", max_length=60, unique=True)
    slug = models.SlugField(max_length=80, unique=True, blank=True)
    order = models.PositiveSmallIntegerField("ordem", default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "categoria"
        verbose_name_plural = "categorias"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:list") + f"?categoria={self.slug}"


class Brand(models.Model):
    name = models.CharField("nome", max_length=80, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "marca"
        verbose_name_plural = "marcas"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)


def promo_active_q(prefix: str = "") -> Q:
    """Condição de promoção ativa: tem preço promocional e a data de término não passou."""
    today = timezone.localdate()
    return (
        Q(**{f"{prefix}promo_price__isnull": False, f"{prefix}promo_price__gt": 0})
        & (Q(**{f"{prefix}promo_until__isnull": True}) | Q(**{f"{prefix}promo_until__gte": today}))
    )


class PerfumeQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(is_active=True)

    def on_sale(self):
        """Perfumes com promoção ativa hoje."""
        return self.filter(promo_active_q())

    def with_final_price(self):
        """Anota 'final_price' = preço promocional (se a promoção estiver ativa) ou preço normal."""
        return self.annotate(
            final_price=Case(
                When(promo_active_q(), then=F("promo_price")),
                default=F("price"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )


class Perfume(models.Model):
    name = models.CharField("nome", max_length=150)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    brand = models.ForeignKey(Brand, verbose_name="marca", on_delete=models.PROTECT, related_name="perfumes")
    categories = models.ManyToManyField(Category, verbose_name="categorias", related_name="perfumes")
    volume_ml = models.PositiveIntegerField("volume (ml)", default=100)
    price = models.DecimalField("preço (R$)", max_digits=10, decimal_places=2)
    promo_price = models.DecimalField("preço promocional (R$)", max_digits=10, decimal_places=2,
                                      null=True, blank=True,
                                      help_text="Opcional. Deixe vazio se não estiver em promoção.")
    promo_until = models.DateField("promoção válida até", null=True, blank=True,
                                   help_text="Opcional. No dia seguinte, o preço volta ao normal sozinho.")
    description = models.TextField("descrição", blank=True)
    notes_top = models.CharField("notas de topo", max_length=255, blank=True,
                                 help_text="Separe por vírgula. Ex.: Bergamota, Pimenta-rosa")
    notes_heart = models.CharField("notas de coração", max_length=255, blank=True)
    notes_base = models.CharField("notas de fundo", max_length=255, blank=True)
    in_stock = models.BooleanField("disponível", default=True,
                                   help_text="Desmarque para mostrar o selo “Esgotado”.")
    is_new = models.BooleanField("lançamento", default=False)
    is_bestseller = models.BooleanField("mais vendido", default=False)
    is_active = models.BooleanField("visível no site", default=True)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    objects = PerfumeQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "perfume"
        verbose_name_plural = "perfumes"

    def __str__(self):
        return f"{self.name} – {self.volume_ml}ml"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, f"{self.name} {self.brand.name} {self.volume_ml}ml")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:detail", args=[self.slug])

    # ---------- Ajudantes usados nos templates ----------
    @property
    def has_promo(self) -> bool:
        """Promoção ativa: tem preço promocional menor e a data de término não passou."""
        if not (self.promo_price and self.promo_price < self.price):
            return False
        return self.promo_until is None or self.promo_until >= timezone.localdate()

    @property
    def savings(self):
        """Quanto o cliente economiza na promoção (R$)."""
        return self.price - self.promo_price if self.has_promo else 0

    @property
    def promo_expired(self) -> bool:
        """Tinha promoção, mas a data de término já passou."""
        return bool(self.promo_price and self.promo_until and self.promo_until < timezone.localdate())

    @property
    def promo_days_left(self):
        """Dias até o fim da promoção (0 = termina hoje). None se não tiver data."""
        if not (self.has_promo and self.promo_until):
            return None
        return (self.promo_until - timezone.localdate()).days

    @property
    def current_price(self):
        return self.promo_price if self.has_promo else self.price

    @property
    def discount_percent(self) -> int:
        if not self.has_promo:
            return 0
        return round(100 - (self.promo_price / self.price * 100))

    @property
    def main_image(self):
        images = list(self.images.all())  # aproveita prefetch_related
        return images[0] if images else None

    @staticmethod
    def _split(notes: str):
        return [n.strip() for n in notes.split(",") if n.strip()]

    @property
    def notes(self):
        return [
            ("Topo", self._split(self.notes_top)),
            ("Coração", self._split(self.notes_heart)),
            ("Fundo", self._split(self.notes_base)),
        ]

    @property
    def has_notes(self):
        return any(items for _, items in self.notes)

    def whatsapp_message(self) -> str:
        return f"Olá! Tenho interesse no perfume {self.name} – {self.volume_ml}ml. Ainda está disponível?"

    def whatsapp_url(self, phone: str) -> str:
        return f"https://wa.me/{phone}?text={quote(self.whatsapp_message())}"


class PerfumeImage(models.Model):
    perfume = models.ForeignKey(Perfume, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("foto", upload_to="perfumes/")
    thumb = models.ImageField("miniatura", upload_to="perfumes/thumbs/", blank=True, editable=False)
    order = models.PositiveSmallIntegerField("ordem", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "foto"
        verbose_name_plural = "fotos"

    def __str__(self):
        return f"Foto de {self.perfume}"

    def save(self, *args, **kwargs):
        is_new_file = self.image and not getattr(self.image, "_committed", True)
        optimize_field(self.image, max_size=1500)
        super().save(*args, **kwargs)
        if is_new_file or not self.thumb:
            thumb = make_thumbnail(self.image, max_size=640)
            self.thumb.save(thumb.name, thumb, save=False)
            super().save(update_fields=["thumb"])

    def delete(self, *args, **kwargs):
        storage_files = [(f.storage, f.name) for f in (self.image, self.thumb) if f]
        super().delete(*args, **kwargs)
        for storage, name in storage_files:
            storage.delete(name)

    @property
    def thumb_url(self):
        return (self.thumb or self.image).url
