"""Disponibiliza as informações da loja em todos os templates."""
from urllib.parse import quote

from django.conf import settings
from django.db.utils import DatabaseError

from .models import SiteConfig


def store(request):
    try:
        config = SiteConfig.load()
    except DatabaseError:  # banco ainda sem migrações
        config = SiteConfig()
    return {
        "store": config,
        "SITE_URL": settings.SITE_URL,
        "whatsapp_general_url": (
            f"{config.whatsapp_url}?text="
            + quote("Olá! Vim pelo site da Select Perfumes e gostaria de atendimento.")
        ),
    }
