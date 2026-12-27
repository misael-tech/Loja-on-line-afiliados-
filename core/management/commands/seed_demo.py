"""
Cria (ou remove) produtos FICTÍCIOS de demonstração.

Uso manual:
    python manage.py seed_demo            # cria os dados de demonstração (idempotente)
    python manage.py seed_demo --clear    # remove SOMENTE os dados de demonstração

Garantias:
  * Nunca é chamado automaticamente (nem em build.sh, nem em migrations, nem em testes de deploy).
  * Não duplica: produtos já existentes (pelo slug) são ignorados.
  * Recusa rodar com DEBUG=False (produção), a menos que use --allow-production.
  * Dados de demonstração são identificados de 3 formas: título "[DEMO] ...",
    slug "demo-...", e link https://example.com/demo/... (domínio reservado, não leva a lugar nenhum).
  * `--clear` só apaga itens que atendem a TODOS esses critérios; produtos reais nunca são tocados.
"""

from decimal import Decimal
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image, ImageDraw, ImageFont

from catalog.models import Category, Product

DEMO_SLUG_PREFIX = "demo-"
DEMO_URL_PREFIX = "https://example.com/demo/"
DEMO_TITLE_PREFIX = "[DEMO] "

DEMO_CATEGORIES = [
    ("Casa e Cozinha", 1),
    ("Eletrônicos", 2),
    ("Moda e Acessórios", 3),
    ("Esporte e Lazer", 4),
]

# (slug, título, categoria, plataforma, preço, preço anterior, destaque, cliques fictícios)
DEMO_PRODUCTS = [
    ("fone-bluetooth", "Fone Bluetooth Sem Fio", "Eletrônicos", "shopee", "89.90", "149.90", True, 42),
    ("air-fryer-4l", "Air Fryer Digital 4L", "Casa e Cozinha", "amazon", "299.00", "399.00", True, 37),
    ("smartwatch-fitness", "Smartwatch Fitness", "Eletrônicos", "mercadolivre", "159.90", "259.90", True, 25),
    ("camiseta-basica", "Camiseta Básica de Algodão", "Moda e Acessórios", "shopee", "39.90", None, False, 18),
    ("kit-panelas", "Kit 3 Panelas Antiaderentes", "Casa e Cozinha", "other", "189.90", None, False, 12),
    ("mochila-esportiva", "Mochila Esportiva Resistente", "Esporte e Lazer", "amazon", "119.90", "169.90", False, 9),
    ("garrafa-termica", "Garrafa Térmica 1L", "Esporte e Lazer", "mercadolivre", "49.90", "69.90", False, 5),
    ("carregador-usb-c", "Carregador Turbo USB-C 65W", "Eletrônicos", "shopee", "79.90", "99.90", False, 3),
]

PALETTE = ["#0f766e", "#2563eb", "#9333ea", "#ea580c", "#db2777", "#4d7c0f", "#0369a1", "#b45309"]


def demo_image(title, color):
    """Imagem placeholder com a palavra DEMONSTRAÇÃO bem visível."""
    img = Image.new("RGB", (600, 600), color)
    draw = ImageDraw.Draw(img)
    big = ImageFont.load_default(size=54)
    small = ImageFont.load_default(size=28)
    draw.text((300, 250), "DEMONSTRAÇÃO", font=big, fill="white", anchor="mm")
    draw.text((300, 330), "produto fictício", font=small, fill="white", anchor="mm")
    draw.text((300, 400), title[:34], font=small, fill="white", anchor="mm")
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return ContentFile(buf.getvalue())


def demo_products_queryset():
    """Somente itens que cumprem TODOS os critérios de demonstração."""
    return Product.objects.filter(
        slug__startswith=DEMO_SLUG_PREFIX,
        title__startswith=DEMO_TITLE_PREFIX,
        affiliate_url__startswith=DEMO_URL_PREFIX,
    )


class Command(BaseCommand):
    help = "Cria ou remove produtos fictícios de demonstração (execução manual)."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Remove apenas os dados de demonstração.")
        parser.add_argument("--allow-production", action="store_true",
                            help="Permite CRIAR dados demo com DEBUG=False (não recomendado).")

    def handle(self, *args, **options):
        if options["clear"]:
            return self.clear()
        if not settings.DEBUG and not options["allow_production"]:
            raise CommandError(
                "Recusado: DEBUG=False (parece produção). seed_demo é para desenvolvimento/demonstração. "
                "Use --allow-production somente se tiver certeza."
            )
        self.seed()

    @transaction.atomic
    def seed(self):
        categories = {}
        for name, order in DEMO_CATEGORIES:
            category, _ = Category.objects.get_or_create(slug=self._cat_slug(name), defaults={"name": f"[DEMO] {name}", "order": 100 + order})
            categories[name] = category

        created = skipped = 0
        for i, (slug, title, cat, platform, price, old_price, featured, clicks) in enumerate(DEMO_PRODUCTS):
            full_slug = f"{DEMO_SLUG_PREFIX}{slug}"
            if Product.objects.filter(slug=full_slug).exists():
                skipped += 1
                continue
            product = Product(
                slug=full_slug,
                title=f"{DEMO_TITLE_PREFIX}{title}",
                category=categories[cat],
                platform=platform,
                affiliate_url=f"{DEMO_URL_PREFIX}{slug}",
                price=Decimal(price),
                old_price=Decimal(old_price) if old_price else None,
                short_description="Produto fictício para demonstração do layout.",
                description=("Este é um produto de DEMONSTRAÇÃO, criado pelo comando seed_demo. "
                             "Ele não existe e o link não leva a nenhuma loja."),
                is_featured=featured,
                click_count=clicks,
            )
            product.image.save(f"{slug}.png", demo_image(title, PALETTE[i % len(PALETTE)]), save=False)
            product.save()
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Demonstração: {created} produto(s) criado(s), {skipped} já existia(m). "
            "Para remover: python manage.py seed_demo --clear"))

    @staticmethod
    def _cat_slug(name):
        from django.utils.text import slugify
        return f"{DEMO_SLUG_PREFIX}{slugify(name)}"

    @transaction.atomic
    def clear(self):
        removed = 0
        for product in demo_products_queryset():
            if product.image:
                product.image.delete(save=False)  # remove também o arquivo (disco ou Supabase)
            product.delete()  # cliques ligados caem em cascata
            removed += 1
        # Categorias demo ficam apenas se ainda tiverem produtos (reais) associados.
        cats = Category.objects.filter(slug__startswith=DEMO_SLUG_PREFIX, name__startswith="[DEMO] ",
                                       products__isnull=True)
        cats_removed = cats.count()
        cats.delete()
        self.stdout.write(self.style.SUCCESS(
            f"Removidos {removed} produto(s) e {cats_removed} categoria(s) de demonstração. "
            "Dados reais não foram alterados."))
