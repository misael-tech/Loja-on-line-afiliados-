import shutil
import tempfile

from django.test import TestCase, override_settings

from catalog.models import Product
from catalog.tests.helpers import make_category, make_product

TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class CatalogViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = make_category("Casa")
        cls.other = make_category("Moda")
        cls.p1 = make_product("Aspirador Robô", category=cls.cat, price="500", old_price="700", is_featured=True)
        cls.p2 = make_product("Camiseta Básica", category=cls.other, price="30")
        cls.hidden = make_product("Produto Oculto", is_active=False)
        cls.inactive_cat = make_category("Inativa", is_active=False)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def test_home(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Aspirador Robô")
        self.assertContains(r, "-29%")
        self.assertContains(r, "R$ 500,00")
        self.assertNotContains(r, "Produto Oculto")
        self.assertNotContains(r, "Inativa")

    def test_list_pagination(self):
        for i in range(15):
            make_product(f"Item {i}", category=self.cat)
        r = self.client.get("/produtos/")
        self.assertEqual(len(r.context["products"]), 12)
        r2 = self.client.get("/produtos/?page=2")
        self.assertEqual(r2.status_code, 200)
        self.assertContains(r2, 'name="robots" content="noindex')
        self.assertEqual(self.client.get("/produtos/?page=abc").status_code, 200)  # tolerante a entrada inválida

    def test_search(self):
        r = self.client.get("/produtos/?q=camiseta")
        self.assertContains(r, "Camiseta Básica")
        self.assertNotContains(r, "Aspirador")
        self.assertContains(r, "noindex")

    def test_search_no_results(self):
        self.assertContains(self.client.get("/produtos/?q=zzzz"), "Nenhum produto encontrado")

    def test_search_is_escaped(self):
        r = self.client.get('/produtos/?q=<script>alert(1)</script>')
        self.assertNotContains(r, "<script>alert(1)</script>")

    def test_sorting(self):
        r = self.client.get("/produtos/?ordem=menor-preco")
        titles = [p.title for p in r.context["products"]]
        self.assertEqual(titles, ["Camiseta Básica", "Aspirador Robô"])
        r = self.client.get("/produtos/?ordem=invalida; DROP TABLE")
        self.assertEqual(r.status_code, 200)

    def test_category(self):
        r = self.client.get(f"/categoria/{self.cat.slug}/")
        self.assertContains(r, "Aspirador Robô")
        self.assertNotContains(r, "Camiseta Básica")

    def test_inactive_category_404(self):
        self.assertEqual(self.client.get(f"/categoria/{self.inactive_cat.slug}/").status_code, 404)

    def test_detail(self):
        r = self.client.get(self.p1.get_absolute_url())
        self.assertContains(r, "Aspirador Robô")
        self.assertContains(r, f"/ir/{self.p1.slug}/")
        self.assertContains(r, "rel=\"nofollow sponsored")
        # o link de afiliado real não é exposto diretamente na página
        self.assertNotContains(r, self.p1.affiliate_url)

    def test_detail_inactive_404(self):
        self.assertEqual(self.client.get(self.hidden.get_absolute_url()).status_code, 404)

    def test_static_pages_and_seo(self):
        for url in ("/sobre/", "/privacidade/", "/aviso-de-afiliados/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        robots = self.client.get("/robots.txt")
        self.assertContains(robots, "Disallow: /ir/")
        sitemap = self.client.get("/sitemap.xml")
        self.assertContains(sitemap, self.p1.slug)
        self.assertNotContains(sitemap, self.hidden.slug)

    def test_custom_404(self):
        self.assertEqual(self.client.get("/nao-existe/").status_code, 404)

    def test_site_name_from_settings(self):
        with override_settings(SITE_NAME="Loja Teste XYZ"):
            self.assertContains(self.client.get("/"), "Loja Teste XYZ")
