"""Sitemap para o Google encontrar todas as páginas."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Perfume


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return ["core:home", "catalog:list", "core:promotions", "core:about", "core:contact"]

    def location(self, item):
        return reverse(item)


class PerfumeSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return Perfume.objects.visible()

    def lastmod(self, obj):
        return obj.updated_at
