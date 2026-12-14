"""Testes automáticos: python manage.py test"""
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Brand, Category, Perfume


class SiteTests(TestCase):
    def setUp(self):
        self.brand = Brand.objects.create(name="Lattafa")
        self.cat = Category.objects.create(name="Árabes")
        self.p = Perfume.objects.create(name="Asad", brand=self.brand, volume_ml=100,
                                        price=Decimal("289.90"), promo_price=Decimal("249.90"))
        self.p.categories.add(self.cat)

    def test_public_pages(self):
        for url in ["/", "/catalogo/", "/sobre/", "/contato/", "/sitemap.xml", "/robots.txt",
                    self.p.get_absolute_url(), "/catalogo/?categoria=arabes&preco=150-300&q=asa"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_whatsapp_message(self):
        html = self.client.get(self.p.get_absolute_url()).content.decode()
        self.assertIn("Tenho%20interesse%20no%20perfume%20Asad%20%E2%80%93%20100ml", html)

    def test_price_filter_uses_promo(self):
        r = self.client.get("/catalogo/?preco=150-300")
        self.assertContains(r, "Asad")
        r = self.client.get("/catalogo/?preco=acima-500")
        self.assertNotContains(r, "R$ 249,90")

    def test_admin_url_hidden(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)
        self.assertNotIn(settings.ADMIN_URL, self.client.get("/robots.txt").content.decode())


class PanelTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_superuser("dono", "d@x.com", "Senha!Forte123")
        self.visitor = User.objects.create_user("cliente", "c@x.com", "Senha!Forte123")
        self.brand = Brand.objects.create(name="Armaf")
        self.p = Perfume.objects.create(name="CDN", brand=self.brand, price=Decimal("299"))

    def test_anonymous_redirected(self):
        r = self.client.get(reverse("dashboard:index"))
        self.assertEqual(r.status_code, 302)

    def test_non_staff_gets_404(self):
        self.client.login(username="cliente", password="Senha!Forte123")
        self.assertEqual(self.client.get(reverse("dashboard:index")).status_code, 404)

    def test_owner_toggle_stock(self):
        self.client.login(username="dono", password="Senha!Forte123")
        url = reverse("dashboard:product_toggle", args=[self.p.pk, "in_stock"])
        r = self.client.post(url, HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.json()["value"], False)
        self.p.refresh_from_db()
        self.assertFalse(self.p.in_stock)

    def test_login_lockout(self):
        url = reverse("dashboard:login")
        for _ in range(settings.LOGIN_MAX_ATTEMPTS):
            self.client.post(url, {"username": "dono", "password": "errada"})
        r = self.client.post(url, {"username": "dono", "password": "Senha!Forte123"})
        self.assertContains(r, "Muitas tentativas")
        self.assertNotIn("_auth_user_id", self.client.session)


class PromoTests(TestCase):
    """Promoção pelo painel: janela rápida e formulário."""

    def setUp(self):
        User = get_user_model()
        User.objects.create_superuser("dono", "d@x.com", "Senha!Forte123")
        self.client.login(username="dono", password="Senha!Forte123")
        self.brand = Brand.objects.create(name="Lattafa")
        self.cat = Category.objects.create(name="Masculino")
        self.p = Perfume.objects.create(name="Asad", brand=self.brand, price=Decimal("300.00"))
        self.url = reverse("dashboard:product_promo", args=[self.p.pk])

    def test_quick_promo_by_percent(self):
        self.client.post(self.url, {"action": "apply", "discount_percent": "10"})
        self.p.refresh_from_db()
        self.assertEqual(self.p.promo_price, Decimal("270.00"))
        self.assertEqual(self.p.discount_percent, 10)
        page = self.client.get(self.p.get_absolute_url()).content.decode()
        self.assertIn("R$ 270,00", page)
        self.assertIn("−10%", page)

    def test_quick_promo_by_price_with_comma(self):
        self.client.post(self.url, {"action": "apply", "promo_price": "249,90"})
        self.p.refresh_from_db()
        self.assertEqual(self.p.promo_price, Decimal("249.90"))

    def test_quick_promo_rejects_higher_price(self):
        self.client.post(self.url, {"action": "apply", "promo_price": "350"})
        self.p.refresh_from_db()
        self.assertIsNone(self.p.promo_price)

    def test_quick_promo_remove(self):
        self.p.promo_price = Decimal("250")
        self.p.save()
        self.client.post(self.url, {"action": "remove"})
        self.p.refresh_from_db()
        self.assertIsNone(self.p.promo_price)

    def test_promo_filter_and_stat(self):
        self.p.promo_price = Decimal("250")
        self.p.save()
        Perfume.objects.create(name="Outro", brand=self.brand, price=Decimal("100"))
        r = self.client.get(reverse("dashboard:products") + "?status=promocao")
        self.assertContains(r, "Asad")
        self.assertNotContains(r, "row__name\">Outro")
        self.assertEqual(self.client.get(reverse("dashboard:index")).context["stats"]["on_sale"], 1)

    def _form(self, **extra):
        data = {"name": "Asad", "brand": self.brand.pk, "categories": [self.cat.pk], "volume_ml": "100",
                "price": "300", "promo_price": "", "description": "", "notes_top": "", "notes_heart": "",
                "notes_base": "", "in_stock": "on", "is_active": "on"}
        data.update(extra)
        return self.client.post(reverse("dashboard:product_edit", args=[self.p.pk]), data)

    def test_form_switch_with_percent(self):
        self._form(on_sale="on", discount_percent="20")
        self.p.refresh_from_db()
        self.assertEqual(self.p.promo_price, Decimal("240.00"))

    def test_form_switch_off_clears_promo(self):
        self.p.promo_price = Decimal("250")
        self.p.save()
        self._form(promo_price="250")  # interruptor desligado
        self.p.refresh_from_db()
        self.assertIsNone(self.p.promo_price)

    def test_form_switch_on_without_value_errors(self):
        r = self._form(on_sale="on")
        self.assertContains(r, "Informe o preço promocional ou o desconto")


class PromoUntilTests(TestCase):
    """Data de término da promoção."""

    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        self.today = timezone.localdate()
        self.td = timedelta
        get_user_model().objects.create_superuser("dono", "d@x.com", "Senha!Forte123")
        self.client.login(username="dono", password="Senha!Forte123")
        self.brand = Brand.objects.create(name="Lattafa")
        self.p = Perfume.objects.create(name="Asad", brand=self.brand, price=Decimal("300.00"),
                                        promo_price=Decimal("240.00"))
        self.url = reverse("dashboard:product_promo", args=[self.p.pk])

    def test_active_until_today(self):
        self.p.promo_until = self.today
        self.p.save()
        self.assertTrue(self.p.has_promo)
        self.assertEqual(self.p.promo_days_left, 0)
        page = self.client.get(self.p.get_absolute_url())
        self.assertContains(page, "Último dia!")
        self.assertContains(page, "priceValidUntil")
        self.assertContains(self.client.get("/catalogo/"), "Só hoje")

    def test_expired_goes_back_to_normal_price(self):
        self.p.promo_until = self.today - self.td(days=1)
        self.p.save()
        self.assertFalse(self.p.has_promo)
        self.assertEqual(self.p.current_price, Decimal("300.00"))
        self.assertEqual(Perfume.objects.on_sale().count(), 0)
        # filtro de preço do catálogo usa o preço normal
        self.assertNotContains(self.client.get("/catalogo/?preco=150-300&q=asad"), "R$ 240,00")
        page = self.client.get(self.p.get_absolute_url()).content.decode()
        self.assertNotIn("R$ 240,00", page)
        self.assertEqual(self.client.get(reverse("dashboard:index")).context["stats"]["on_sale"], 0)

    def test_quick_promo_with_date(self):
        until = self.today + self.td(days=5)
        self.client.post(self.url, {"action": "apply", "discount_percent": "10", "promo_until": until.isoformat()})
        self.p.refresh_from_db()
        self.assertEqual(self.p.promo_until, until)
        self.assertEqual(self.p.promo_price, Decimal("270.00"))

    def test_quick_promo_rejects_past_date(self):
        past = self.today - self.td(days=1)
        self.client.post(self.url, {"action": "apply", "discount_percent": "50", "promo_until": past.isoformat()})
        self.p.refresh_from_db()
        self.assertEqual(self.p.promo_price, Decimal("240.00"))  # não mudou
        self.assertIsNone(self.p.promo_until)

    def test_remove_clears_date(self):
        self.p.promo_until = self.today + self.td(days=3)
        self.p.save()
        self.client.post(self.url, {"action": "remove"})
        self.p.refresh_from_db()
        self.assertIsNone(self.p.promo_price)
        self.assertIsNone(self.p.promo_until)

    def test_form_saves_date_and_rejects_past(self):
        cat = Category.objects.create(name="Masculino")
        base = {"name": "Asad", "brand": self.brand.pk, "categories": [cat.pk], "volume_ml": "100",
                "price": "300", "promo_price": "", "description": "", "notes_top": "", "notes_heart": "",
                "notes_base": "", "in_stock": "on", "is_active": "on", "on_sale": "on", "discount_percent": "20"}
        url = reverse("dashboard:product_edit", args=[self.p.pk])
        r = self.client.post(url, {**base, "promo_until": (self.today - self.td(days=2)).isoformat()})
        self.assertContains(r, "não pode ser no passado")
        until = self.today + self.td(days=10)
        self.client.post(url, {**base, "promo_until": until.isoformat()})
        self.p.refresh_from_db()
        self.assertEqual((self.p.promo_price, self.p.promo_until), (Decimal("240.00"), until))


class PromotionsPageTests(TestCase):
    """Seção Promoções do site."""

    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        today = timezone.localdate()
        brand = Brand.objects.create(name="Lattafa")
        self.later = Perfume.objects.create(name="Yara", brand=brand, price=Decimal("200"), promo_price=Decimal("180"))
        self.soon = Perfume.objects.create(name="Khamrah", brand=brand, price=Decimal("300"), promo_price=Decimal("240"),
                                           promo_until=today + timedelta(days=2))
        Perfume.objects.create(name="Vencido", brand=brand, price=Decimal("300"), promo_price=Decimal("200"),
                               promo_until=today - timedelta(days=1))
        Perfume.objects.create(name="Normal", brand=brand, price=Decimal("150"))
        Perfume.objects.create(name="Oculto", brand=brand, price=Decimal("300"), promo_price=Decimal("100"),
                               is_active=False)

    def test_page_lists_only_active_promos_ending_soonest_first(self):
        r = self.client.get(reverse("core:promotions"))
        self.assertEqual([p.name for p in r.context["perfumes"]], ["Khamrah", "Yara"])
        self.assertContains(r, "Economize R$ 60,00")
        self.assertContains(r, "Até <em>20% de desconto</em>", html=False)
        for name in ("Vencido", "Normal", "Oculto"):
            self.assertNotContains(r, name)

    def test_menu_and_home_show_promotions(self):
        home = self.client.get("/")
        self.assertContains(home, 'href="/promocoes/"')
        self.assertContains(home, 'id="promocoes"')
        self.assertIn("/promocoes/", self.client.get("/sitemap.xml").content.decode())

    def test_no_promos_hides_links_and_shows_empty_page(self):
        Perfume.objects.update(promo_price=None)
        home = self.client.get("/")
        self.assertNotContains(home, 'href="/promocoes/"')
        self.assertNotContains(home, 'id="promocoes"')
        self.assertContains(self.client.get("/promocoes/"), "Nenhuma promoção no momento")


class StaticExportTests(TestCase):
    """Versão estática (Netlify)."""

    def test_export_static_generates_site(self):
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        brand = Brand.objects.create(name="Lattafa")
        Perfume.objects.create(name="Asad", brand=brand, price=Decimal("300"), promo_price=Decimal("250"))
        with tempfile.TemporaryDirectory() as tmp, self.settings(STATIC_ROOT=Path(tmp) / "collected"):
            out = Path(tmp) / "dist"
            call_command("export_static", out=str(out), url="https://loja.netlify.app", verbosity=0)
            for page in ["index.html", "catalogo/index.html", "promocoes/index.html", "sobre/index.html",
                         "contato/index.html", "catalogo/asad-lattafa-100ml/index.html", "404.html",
                         "sitemap.xml", "robots.txt", "_headers"]:
                self.assertTrue((out / page).exists(), page)
            catalog = (out / "catalogo/index.html").read_text()
            self.assertIn("static-catalog", catalog)
            self.assertIn('data-brand="lattafa"', catalog)
            self.assertIn("https://loja.netlify.app/catalogo/", (out / "sitemap.xml").read_text())
            self.assertNotIn("painel-select", "".join(p.read_text() for p in out.rglob("*.html")))
