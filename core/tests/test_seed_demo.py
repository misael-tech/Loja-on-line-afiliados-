import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from catalog.models import Category, Product
from catalog.tests.helpers import make_category, make_product
from core.management.commands.seed_demo import DEMO_PRODUCTS
from tracking.models import Click

BASE_DIR = Path(__file__).resolve().parents[2]
TMP_MEDIA = tempfile.mkdtemp()


def run(*args):
    out = StringIO()
    call_command("seed_demo", *args, stdout=out)
    return out.getvalue()


@override_settings(MEDIA_ROOT=TMP_MEDIA, DEBUG=True)
class SeedDemoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def test_creates_clearly_marked_demo_data(self):
        run()
        self.assertEqual(Product.objects.count(), len(DEMO_PRODUCTS))
        for p in Product.objects.all():
            self.assertTrue(p.title.startswith("[DEMO] "))
            self.assertTrue(p.slug.startswith("demo-"))
            self.assertTrue(p.affiliate_url.startswith("https://example.com/demo/"))
            self.assertTrue(p.image.storage.exists(p.image.name))
        self.assertTrue(all(c.name.startswith("[DEMO] ") for c in Category.objects.all()))

    def test_is_idempotent(self):
        run()
        before = (Product.objects.count(), Category.objects.count())
        out = run()
        self.assertEqual((Product.objects.count(), Category.objects.count()), before)
        self.assertIn("0 produto(s) criado(s)", out)

    def test_demo_pages_render(self):
        run()
        self.assertContains(self.client.get("/"), "[DEMO]")
        p = Product.objects.first()
        self.assertEqual(self.client.get(p.get_absolute_url()).status_code, 200)

    def test_clear_removes_only_demo_data_and_files(self):
        real_cat = make_category("Categoria Real")
        real = make_product("Produto Real", category=real_cat)
        run()
        demo_files = [p.image.path for p in Product.objects.filter(slug__startswith="demo-")]
        run("--clear")
        self.assertEqual(list(Product.objects.all()), [real])
        self.assertEqual(list(Category.objects.all()), [real_cat])
        self.assertFalse(any(Path(f).exists() for f in demo_files))
        self.assertTrue(Path(real.image.path).exists())

    def test_clear_removes_clicks_of_demo_products(self):
        run()
        Click.objects.create(product=Product.objects.first())
        run("--clear")
        self.assertEqual(Click.objects.count(), 0)

    def test_clear_never_touches_lookalike_real_products(self):
        # slug com prefixo demo- mas SEM título/link de demo: é produto real e deve sobreviver.
        lookalike = make_product("Produto Real Parecido", slug="demo-meu-produto-real")
        run("--clear")
        self.assertTrue(Product.objects.filter(pk=lookalike.pk).exists())

    def test_clear_keeps_demo_category_that_has_real_products(self):
        run()
        demo_cat = Category.objects.first()
        real = make_product("Real em categoria demo", category=demo_cat)
        run("--clear")
        self.assertTrue(Category.objects.filter(pk=demo_cat.pk).exists())
        self.assertTrue(Product.objects.filter(pk=real.pk).exists())

    def test_clear_with_nothing_to_remove_is_safe(self):
        self.assertIn("Removidos 0", run("--clear"))


@override_settings(MEDIA_ROOT=TMP_MEDIA, DEBUG=False)
class SeedDemoProductionGuardTests(TestCase):
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError):
            run()
        self.assertEqual(Product.objects.count(), 0)

    def test_allows_clear_in_production(self):
        self.assertIn("Removidos", run("--clear"))


class SeedDemoNotAutomaticTests(TestCase):
    def test_not_referenced_by_deploy_files(self):
        for name in ("build.sh", "render.yaml"):
            self.assertNotIn("seed_demo", (BASE_DIR / name).read_text(), name)
