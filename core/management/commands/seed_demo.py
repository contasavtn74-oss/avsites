"""
Cadastra dados de demonstração: categorias, marcas, 6 perfumes com fotos e 2 banners.

Uso:  python manage.py seed_demo
      python manage.py seed_demo --reset   (apaga perfumes/banners antes)

Pode ser executado várias vezes: não duplica registros.
"""
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Brand, Category, Perfume, PerfumeImage
from core.models import Banner, SiteConfig

DEMO_DIR = Path(__file__).resolve().parents[2] / "demo_media"

CATEGORIES = ["Masculino", "Feminino", "Unissex", "Árabes", "Kits e Presentes"]

PERFUMES = [
    {
        "img": "asad", "name": "Asad", "brand": "Lattafa", "cats": ["Masculino", "Árabes"],
        "volume": 100, "price": "289.90", "promo": "249.90", "new": True, "best": True, "stock": True,
        "desc": "Intenso, marcante e sofisticado. Asad é a escolha de quem quer ser lembrado: "
                "uma fragrância âmbar especiada de altíssima projeção e fixação duradoura.",
        "top": "Pimenta-preta, Abacaxi, Tabaco", "heart": "Café, Íris, Patchouli",
        "base": "Âmbar, Baunilha, Benjoim, Labdanum",
    },
    {
        "img": "yara", "name": "Yara", "brand": "Lattafa", "cats": ["Feminino", "Árabes"],
        "volume": 100, "price": "259.90", "promo": None, "new": True, "best": True, "stock": True,
        "desc": "Doce, cremoso e envolvente. Yara traz a delicadeza das orquídeas com um fundo "
                "gourmand irresistível — um dos femininos árabes mais amados do momento.",
        "top": "Orquídea, Heliotrópio, Tangerina", "heart": "Acorde gourmand, Frutas tropicais",
        "base": "Baunilha, Almíscar, Sândalo",
    },
    {
        "img": "khamrah", "name": "Khamrah", "brand": "Lattafa", "cats": ["Unissex", "Árabes"],
        "volume": 100, "price": "329.90", "promo": "279.90", "promo_days": 7, "new": False, "best": True,
        "stock": True,
        "desc": "Quente e licoroso, Khamrah combina especiarias, tâmaras e pralinê em um rastro "
                "elegante, perfeito para noites especiais e dias frios.",
        "top": "Canela, Noz-moscada, Bergamota", "heart": "Tâmaras, Pralinê, Tuberosa",
        "base": "Baunilha, Fava-tonka, Benjoim, Mirra",
    },
    {
        "img": "cdn-intense", "name": "Club de Nuit Intense Man", "brand": "Armaf", "cats": ["Masculino"],
        "volume": 105, "price": "299.90", "promo": None, "new": False, "best": True, "stock": True,
        "desc": "Um clássico moderno: frutado, amadeirado e defumado. Versátil para o trabalho "
                "e inesquecível à noite.",
        "top": "Limão, Abacaxi, Bergamota, Groselha-preta", "heart": "Bétula, Jasmim, Rosa",
        "base": "Almíscar, Âmbar-gris, Patchouli, Baunilha",
    },
    {
        "img": "212-vip-black", "name": "212 VIP Black", "brand": "Carolina Herrera", "cats": ["Masculino"],
        "volume": 100, "price": "649.90", "promo": "589.90", "new": True, "best": False, "stock": False,
        "desc": "Ousado e noturno. 212 VIP Black é para quem vive a noite com estilo: notas "
                "aromáticas de absinto e lavanda sobre um fundo couro e almíscar.",
        "top": "Absinto, Anis, Erva-doce", "heart": "Lavanda",
        "base": "Almíscar negro, Baunilha, Couro",
    },
    {
        "img": "kit-select", "name": "Kit Presente Select", "brand": "Select Perfumes",
        "cats": ["Kits e Presentes", "Unissex"],
        "volume": 100, "price": "199.90", "promo": None, "new": True, "best": False, "stock": True,
        "desc": "O presente perfeito: perfume importado + body splash + embalagem exclusiva "
                "Select com laço dourado. Monte o seu kit com a nossa equipe pelo WhatsApp.",
        "top": "", "heart": "", "base": "",
    },
]


class Command(BaseCommand):
    help = "Cadastra categorias, marcas, 6 perfumes e banners de demonstração."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Apaga perfumes e banners antes.")

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts["reset"]:
            for img in PerfumeImage.objects.all():
                img.delete()
            Perfume.objects.all().delete()
            Banner.objects.all().delete()

        SiteConfig.load()

        cats = {}
        for i, name in enumerate(CATEGORIES):
            cats[name], _ = Category.objects.get_or_create(name=name, defaults={"order": i})

        created = 0
        for data in PERFUMES:
            brand, _ = Brand.objects.get_or_create(name=data["brand"])
            if Perfume.objects.filter(name=data["name"], brand=brand).exists():
                continue
            p = Perfume.objects.create(
                name=data["name"], brand=brand, volume_ml=data["volume"],
                price=Decimal(data["price"]),
                promo_price=Decimal(data["promo"]) if data["promo"] else None,
                description=data["desc"], notes_top=data["top"], notes_heart=data["heart"],
                notes_base=data["base"], is_new=data["new"], is_bestseller=data["best"],
                promo_until=(timezone.localdate() + timedelta(days=data["promo_days"])) if data.get("promo_days") else None,
                in_stock=data["stock"],
            )
            p.categories.set([cats[c] for c in data["cats"]])
            for order, suffix in enumerate(["", "-2"]):
                path = DEMO_DIR / f"{data['img']}{suffix}.jpg"
                if path.exists():
                    with path.open("rb") as fh:
                        PerfumeImage.objects.create(perfume=p, image=File(fh, name=path.name), order=order)
            created += 1

        if not Banner.objects.exists():
            banners = [
                ("banner-1.jpg", "banner-1-mobile.jpg", "", "Fragrâncias importadas 100% originais", 0),
                ("banner-2.jpg", None, "Os árabes mais desejados", "Lattafa, Armaf e muito mais", 1),
            ]
            for img, mobile, title, subtitle, order in banners:
                b = Banner(title=title, subtitle=subtitle, order=order)
                with (DEMO_DIR / img).open("rb") as fh:
                    b.image.save(img, File(fh), save=False)
                if mobile:
                    with (DEMO_DIR / mobile).open("rb") as fh:
                        b.image_mobile.save(mobile, File(fh), save=False)
                b.save()

        self.stdout.write(self.style.SUCCESS(f"Pronto! {created} perfume(s) de demonstração cadastrado(s)."))
