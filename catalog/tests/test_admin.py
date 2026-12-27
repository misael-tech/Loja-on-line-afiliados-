import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from catalog.tests.helpers import make_category, make_product

TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser("admin", "a@a.com", "pw-12345-xyz")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.force_login(self.user)
        make_product("Produto Admin", category=make_category())

    def test_admin_pages_load(self):
        for url in ("/painel-admin/catalog/product/", "/painel-admin/catalog/product/add/",
                    "/painel-admin/catalog/category/", "/painel-admin/tracking/click/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_product_search_and_filters(self):
        r = self.client.get("/painel-admin/catalog/product/?q=Admin&is_active__exact=1")
        self.assertContains(r, "Produto Admin")

    def test_admin_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get("/painel-admin/catalog/product/").status_code, 302)
