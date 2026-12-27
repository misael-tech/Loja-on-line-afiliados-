import shutil
import tempfile

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from catalog.models import Product
from catalog.tests.helpers import make_category, make_image, make_product

TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ProductModelTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def test_slug_generated_and_unique(self):
        a = make_product("Fone Bluetooth")
        b = make_product("Fone Bluetooth")
        self.assertEqual(a.slug, "fone-bluetooth")
        self.assertEqual(b.slug, "fone-bluetooth-2")

    def test_category_slug(self):
        self.assertEqual(make_category("Casa e Cozinha").slug, "casa-e-cozinha")

    def test_discount_percent(self):
        p = make_product(price="75.00", old_price="100.00")
        self.assertEqual(p.discount_percent, 25)

    def test_no_discount_when_old_price_lower_or_missing(self):
        self.assertIsNone(make_product("A", price="100", old_price="80").discount_percent)
        self.assertIsNone(make_product("B", price="100").discount_percent)
        self.assertIsNone(make_product("C", price=None).discount_percent)

    def test_store_label(self):
        self.assertEqual(make_product("A").store_label, "Shopee")
        p = make_product("B", platform=Product.Platform.OTHER, store_name="Magalu")
        self.assertEqual(p.store_label, "Magalu")

    def test_rejects_non_http_url(self):
        for bad in ("javascript:alert(1)", "ftp://x.com/a", "data:text/html,hi"):
            p = Product(title="X", affiliate_url=bad, image=make_image())
            with self.assertRaises(ValidationError, msg=bad):
                p.full_clean()

    def test_accepts_https_url(self):
        Product(title="X", affiliate_url="https://amazon.com.br/dp/123", image=make_image()).full_clean()

    def test_form_rejects_fake_image(self):
        # A validação de conteúdo da imagem ocorre no formulário (usado pelo Admin).
        from django.forms import modelform_factory

        form_class = modelform_factory(Product, fields=["title", "affiliate_url", "image"])
        fake = SimpleUploadedFile("a.png", b"not an image", content_type="image/png")
        form = form_class({"title": "X", "affiliate_url": "https://a.com"}, {"image": fake})
        self.assertFalse(form.is_valid())
        self.assertIn("image", form.errors)

    def test_form_accepts_real_image(self):
        from django.forms import modelform_factory

        form_class = modelform_factory(Product, fields=["title", "affiliate_url", "image"])
        form = form_class({"title": "X", "affiliate_url": "https://a.com"}, {"image": make_image()})
        self.assertTrue(form.is_valid(), form.errors)

    def test_image_path_is_randomized(self):
        p = make_product("Teste")
        self.assertRegex(p.image.name, r"^produtos/[0-9a-f]{32}\.png$")
