"""Modelos gerais do site: banners da página inicial e configurações da loja."""
from django.db import models

from .images import optimize_field


class Banner(models.Model):
    """Banner (imagem de fundo) do topo da página inicial."""

    title = models.CharField("título", max_length=120, blank=True,
                             help_text="Opcional. Se vazio, aparece o slogan da loja.")
    subtitle = models.CharField("subtítulo", max_length=200, blank=True)
    image = models.ImageField("imagem", upload_to="banners/",
                              help_text="Ideal: foto horizontal, pelo menos 1920×1080.")
    image_mobile = models.ImageField("imagem para celular", upload_to="banners/", blank=True,
                                     help_text="Opcional. Foto vertical (ex.: 1080×1600).")
    button_text = models.CharField("texto do botão", max_length=40, default="Ver catálogo")
    button_link = models.CharField("link do botão", max_length=200, default="/catalogo/")
    order = models.PositiveSmallIntegerField("ordem", default=0)
    is_active = models.BooleanField("ativo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "banner"
        verbose_name_plural = "banners"

    def __str__(self):
        return self.title or f"Banner #{self.pk}"

    def save(self, *args, **kwargs):
        optimize_field(self.image, max_size=2200)
        optimize_field(self.image_mobile, max_size=1600)
        super().save(*args, **kwargs)


class SiteConfig(models.Model):
    """Configurações únicas da loja (editáveis no painel)."""

    whatsapp = models.CharField("WhatsApp (só números, com DDI)", max_length=20, default="5582993636474")
    whatsapp_display = models.CharField("WhatsApp (como aparece no site)", max_length=30,
                                        default="(82) 99363-6474")
    instagram = models.CharField("Instagram (sem @)", max_length=60, default="selectperfumes.oficial")
    address = models.CharField("endereço", max_length=200,
                               default="Rua Goiás, nº 21 – São José da Laje/AL")
    opening_hours = models.TextField(
        "horário de funcionamento",
        default="Segunda a sexta: 8h às 18h\nSábado: 8h às 14h\nDomingo: fechado",
        help_text="Uma linha por dia/período.",
    )
    about_text = models.TextField(
        "história da loja",
        default=(
            "A Select Perfumes nasceu de uma paixão: aproximar as pessoas de São José da Laje "
            "e região das grandes fragrâncias do mundo. Cada perfume da nossa vitrine é "
            "escolhido a dedo, com garantia de originalidade e procedência.\n\n"
            "Mais do que vender perfumes, ajudamos você a encontrar a assinatura olfativa "
            "perfeita para cada momento — do dia a dia às ocasiões inesquecíveis. "
            "Tornamo-nos referência em perfumaria importada na cidade graças à confiança de "
            "cada cliente que passa pela nossa loja."
        ),
    )
    facade_image = models.ImageField("foto da fachada", upload_to="loja/", blank=True)

    class Meta:
        verbose_name = "configuração da loja"
        verbose_name_plural = "configurações da loja"

    def __str__(self):
        return "Configurações da loja"

    def save(self, *args, **kwargs):
        self.pk = 1  # sempre um único registro
        optimize_field(self.facade_image, max_size=1800)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "SiteConfig":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def hours_lines(self):
        return [line.strip() for line in self.opening_hours.splitlines() if line.strip()]

    @property
    def whatsapp_url(self):
        return f"https://wa.me/{self.whatsapp}"

    @property
    def instagram_url(self):
        return f"https://www.instagram.com/{self.instagram}/"
