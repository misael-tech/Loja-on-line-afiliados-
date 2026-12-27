import os
import subprocess
import sys
from pathlib import Path

from django.test import TestCase, override_settings

BASE_DIR = Path(__file__).resolve().parents[2]


class HealthCheckTests(TestCase):
    def test_healthz_ok(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class SettingsTests(TestCase):
    def test_site_name_is_configurable(self):
        from django.conf import settings

        self.assertTrue(settings.SITE_NAME)

    def _run_prod(self, extra_env):
        env = {"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": "config.settings.prod"}
        env.update(extra_env)
        return subprocess.run(
            [sys.executable, "-c", "import django; django.setup(); from django.conf import settings; settings.DEBUG"],
            cwd=BASE_DIR, env=env, capture_output=True, text=True,
        )

    def test_prod_fails_without_required_variables(self):
        result = self._run_prod({})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)

    def test_prod_starts_on_render_without_allowed_hosts(self):
        """No Render, ALLOWED_HOSTS é opcional: RENDER_EXTERNAL_HOSTNAME é adicionado sozinho."""
        env = {
            "SECRET_KEY": "x" * 60, "DATABASE_URL": "postgresql://u:p@localhost:5432/db",
            "RENDER_EXTERNAL_HOSTNAME": "meu-app.onrender.com",
            "SUPABASE_S3_ENDPOINT": "https://abc.supabase.co/storage/v1/s3", "SUPABASE_S3_REGION": "sa-east-1",
            "SUPABASE_BUCKET": "produtos", "SUPABASE_S3_ACCESS_KEY_ID": "fake", "SUPABASE_S3_SECRET_ACCESS_KEY": "fake",
            "SUPABASE_PUBLIC_MEDIA_URL": "https://abc.supabase.co/storage/v1/object/public/produtos",
        }
        result = subprocess.run(
            [sys.executable, "-c", "import django; django.setup(); from django.conf import settings as s; "
             "print(s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS)"],
            cwd=BASE_DIR, env={"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": "config.settings.prod", **env},
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("meu-app.onrender.com", result.stdout)
        self.assertIn("https://meu-app.onrender.com", result.stdout)

    def test_prod_starts_with_all_variables(self):
        result = self._run_prod({
            "SECRET_KEY": "x" * 60,
            "ALLOWED_HOSTS": "example.com",
            "DATABASE_URL": "postgresql://u:p@localhost:5432/db",
            "SUPABASE_S3_ENDPOINT": "https://abc.supabase.co/storage/v1/s3",
            "SUPABASE_S3_REGION": "sa-east-1",
            "SUPABASE_BUCKET": "produtos",
            "SUPABASE_S3_ACCESS_KEY_ID": "fake",
            "SUPABASE_S3_SECRET_ACCESS_KEY": "fake",
            "SUPABASE_PUBLIC_MEDIA_URL": "https://abc.supabase.co/storage/v1/object/public/produtos",
        })
        self.assertEqual(result.returncode, 0, result.stderr)
