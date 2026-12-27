import shutil
import tempfile
from datetime import timedelta
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from catalog.tests.helpers import make_product
from tracking.models import Click

TMP_MEDIA = tempfile.mkdtemp()
BROWSER = {"HTTP_USER_AGENT": "Mozilla/5.0 (X11; Linux x86_64) Firefox/120.0"}


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class TrackingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product = make_product("Tênis Corrida", affiliate_url="https://www.amazon.com.br/dp/B000?tag=minha-20")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def go(self, **extra):
        return self.client.get(f"/ir/{self.product.slug}/", **extra)

    def test_redirects_to_affiliate_url_and_counts(self):
        r = self.go(HTTP_REFERER="https://loja.test/", **BROWSER)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "https://www.amazon.com.br/dp/B000?tag=minha-20")
        self.assertEqual(r["Cache-Control"], "no-store")
        self.product.refresh_from_db()
        self.assertEqual(self.product.click_count, 1)
        click = Click.objects.get()
        self.assertEqual(click.product, self.product)
        self.assertEqual(click.referrer, "https://loja.test/")
        self.assertEqual(len(click.visitor_hash), 64)

    def test_does_not_store_raw_ip(self):
        self.go(REMOTE_ADDR="203.0.113.7", **BROWSER)
        click = Click.objects.get()
        self.assertNotIn("203.0.113.7", f"{click.visitor_hash}{click.user_agent}{click.referrer}")

    def test_bots_are_redirected_but_not_counted(self):
        r = self.go(HTTP_USER_AGENT="Googlebot/2.1")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.go().status_code, 302)  # sem user-agent
        self.assertEqual(Click.objects.count(), 0)

    def test_double_click_deduplicated(self):
        self.go(**BROWSER)
        self.go(**BROWSER)
        self.assertEqual(Click.objects.count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.click_count, 1)

    def test_click_counted_again_after_window(self):
        self.go(**BROWSER)
        Click.objects.update(created_at=timezone.now() - timedelta(minutes=5))
        self.go(**BROWSER)
        self.assertEqual(Click.objects.count(), 2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.click_count, 2)

    def test_different_visitors_counted(self):
        self.go(REMOTE_ADDR="198.51.100.1", **BROWSER)
        self.go(REMOTE_ADDR="198.51.100.2", **BROWSER)
        self.assertEqual(Click.objects.count(), 2)

    def test_inactive_product_404(self):
        self.product.is_active = False
        self.product.save()
        self.assertEqual(self.go(**BROWSER).status_code, 404)

    def test_unknown_product_404(self):
        self.assertEqual(self.client.get("/ir/nao-existe/", **BROWSER).status_code, 404)

    def test_post_not_allowed(self):
        self.assertEqual(self.client.post(f"/ir/{self.product.slug}/", **BROWSER).status_code, 405)

    def test_unsafe_scheme_never_redirects(self):
        type(self.product).objects.filter(pk=self.product.pk).update(affiliate_url="javascript:alert(1)")
        self.assertEqual(self.go(**BROWSER).status_code, 404)

    def test_tracking_failure_does_not_block_redirect(self):
        with mock.patch("tracking.views.Click.objects.create", side_effect=RuntimeError("db down")):
            with self.assertLogs("tracking.views", level="ERROR"):
                r = self.go(**BROWSER)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Click.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.click_count, 0)  # transação revertida: contagem consistente

    def test_popular_section_on_home(self):
        self.go(**BROWSER)
        self.assertContains(self.client.get("/"), "Mais acessados")
