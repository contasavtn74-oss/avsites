"""
Gera a VERSÃO ESTÁTICA do site público (para hospedar no Netlify ou similar).

    python manage.py export_static --out dist --url https://seusite.netlify.app

O Netlify não roda Python/Django em produção. Este comando usa o próprio Django
para desenhar cada página e salva tudo como arquivos HTML, junto com CSS, JS e
fotos. O resultado é uma vitrine rápida e segura, com estas limitações:

  * o painel do dono NÃO é exportado (precisa de servidor e banco de dados);
  * os dados são os do banco no momento da exportação: para refletir mudanças
    (novos perfumes, promoções que venceram...), gere o site de novo;
  * os filtros e a busca do catálogo rodam no navegador (static/js/static-catalog.js).
"""
import os
import shutil
from pathlib import Path
from urllib.parse import urlparse

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.test import Client, RequestFactory, override_settings

from catalog.models import Perfume


class Command(BaseCommand):
    help = "Exporta o site público como arquivos estáticos (pasta pronta para o Netlify)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="dist", help="Pasta de saída (padrão: dist).")
        parser.add_argument("--url", default=os.getenv("URL") or settings.SITE_URL,
                            help="Endereço público do site (o Netlify informa na variável URL).")

    def handle(self, *args, **opts):
        out = Path(opts["out"]).resolve()
        site_url = opts["url"].rstrip("/")
        parsed = urlparse(site_url)
        host = parsed.netloc or "localhost"
        secure = parsed.scheme == "https"

        if out.exists():
            shutil.rmtree(out)
        out.mkdir(parents=True)

        self.stdout.write("Coletando arquivos estáticos (CSS, JS, imagens)...")
        call_command("collectstatic", interactive=False, verbosity=0)

        with override_settings(STATIC_EXPORT=True, SITE_URL=site_url,
                               ALLOWED_HOSTS=[host, "testserver"], SECURE_SSL_REDIRECT=False):
            client = Client(HTTP_HOST=host)

            pages = ["/", "/catalogo/", "/promocoes/", "/sobre/", "/contato/"]
            pages += [p.get_absolute_url() for p in Perfume.objects.visible()]
            for url in pages:
                self._save(client, url, out / url.strip("/") / "index.html", secure)

            for url, name in (("/sitemap.xml", "sitemap.xml"), ("/robots.txt", "robots.txt")):
                self._save(client, url, out / name, secure)

            # Página 404 (o Netlify usa o arquivo 404.html da raiz)
            from core.views import page_not_found
            request = RequestFactory().get("/pagina-inexistente/", HTTP_HOST=host, secure=secure)
            (out / "404.html").write_bytes(page_not_found(request).content)

        # CSS/JS/imagens do site e fotos enviadas
        shutil.copytree(settings.STATIC_ROOT, out / "static")
        if Path(settings.MEDIA_ROOT).exists():
            shutil.copytree(settings.MEDIA_ROOT, out / "media")

        # Cabeçalhos de segurança e cache do Netlify
        (out / "_headers").write_text(
            "/*\n"
            "  X-Frame-Options: DENY\n"
            "  X-Content-Type-Options: nosniff\n"
            "  Referrer-Policy: strict-origin-when-cross-origin\n"
            "/static/*\n"
            "  Cache-Control: public, max-age=31536000, immutable\n"
            "/media/*\n"
            "  Cache-Control: public, max-age=604800\n"
        )

        total = sum(1 for _ in out.rglob("*.html"))
        self.stdout.write(self.style.SUCCESS(f"Site estático gerado em {out} ({total} páginas) para {site_url}"))

    def _save(self, client, url, path, secure):
        response = client.get(url, secure=secure)
        if response.status_code != 200:
            raise CommandError(f"{url} respondeu {response.status_code}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
