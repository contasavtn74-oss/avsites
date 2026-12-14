"""Disponibiliza as informações da loja em todos os templates."""
from urllib.parse import quote

from django.conf import settings
from django.db.utils import DatabaseError

from catalog.models import Perfume

from .models import SiteConfig


def store(request):
    try:
        config = SiteConfig.load()
        promo_count = Perfume.objects.visible().on_sale().count()
    except DatabaseError:  # banco ainda sem migrações
        config, promo_count = SiteConfig(), 0
    return {
        "store": config,
        # O link "Promoções" só aparece no menu quando existe alguma promoção ativa
        "promo_count": promo_count,
        "SITE_URL": settings.SITE_URL,
        "STATIC_SITE": getattr(settings, "STATIC_EXPORT", False),
        "whatsapp_general_url": (
            f"{config.whatsapp_url}?text="
            + quote("Olá! Vim pelo site da Select Perfumes e gostaria de atendimento.")
        ),
    }
