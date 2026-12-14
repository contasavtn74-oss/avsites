"""Rotas principais do site Select Perfumes."""
from django.conf import settings
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path, re_path
from django.views.static import serve

from catalog.sitemaps import PerfumeSitemap, StaticSitemap
from core import views as core_views

sitemaps = {"paginas": StaticSitemap, "perfumes": PerfumeSitemap}

urlpatterns = [
    path("", include("core.urls")),
    path("catalogo/", include("catalog.urls")),
    # Painel do dono – URL secreta definida em ADMIN_URL (.env)
    path(f"{settings.ADMIN_URL}/", include("dashboard.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("robots.txt", core_views.robots_txt, name="robots"),
]

# Fotos enviadas: servidas pelo Django em desenvolvimento ou quando SERVE_MEDIA=True
if settings.DEBUG or settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]

handler404 = "core.views.page_not_found"
handler500 = "core.views.server_error"
