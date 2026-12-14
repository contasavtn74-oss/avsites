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
