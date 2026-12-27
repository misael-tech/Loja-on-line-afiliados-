"""Testes OFFLINE da integração com Supabase (nenhuma conexão externa é feita)."""
import json
import os
import subprocess
import sys
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.files.storage import FileSystemStorage, storages
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from config.settings.base import build_storages

BASE_DIR = Path(__file__).resolve().parents[2]

FAKE_SUPABASE_ENV = {
    "SUPABASE_S3_ENDPOINT": "https://abcdefgh.supabase.co/storage/v1/s3",
    "SUPABASE_S3_REGION": "sa-east-1",
    "SUPABASE_BUCKET": "produtos",
    "SUPABASE_S3_ACCESS_KEY_ID": "FAKEKEY",
    "SUPABASE_S3_SECRET_ACCESS_KEY": "FAKESECRET",
    "SUPABASE_PUBLIC_MEDIA_URL": "https://abcdefgh.supabase.co/storage/v1/object/public/produtos/",
}


class StorageConfigTests(SimpleTestCase):
    def test_local_storage_by_default(self):
        cfg = build_storages(False)
        self.assertEqual(cfg["default"]["BACKEND"], "django.core.files.storage.FileSystemStorage")

    def test_supabase_storage_options(self):
        with mock.patch.dict(os.environ, FAKE_SUPABASE_ENV):
            cfg = build_storages(True)
        self.assertEqual(cfg["default"]["BACKEND"], "storages.backends.s3.S3Storage")
        opts = cfg["default"]["OPTIONS"]
        self.assertEqual(opts["endpoint_url"], FAKE_SUPABASE_ENV["SUPABASE_S3_ENDPOINT"])
        self.assertEqual(opts["bucket_name"], "produtos")
        self.assertEqual(opts["addressing_style"], "path")
        self.assertFalse(opts["querystring_auth"])
        self.assertFalse(opts["file_overwrite"])
        self.assertEqual(opts["custom_domain"], "abcdefgh.supabase.co/storage/v1/object/public/produtos")

    def test_supabase_storage_requires_variables(self):
        from django.core.exceptions import ImproperlyConfigured

        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ImproperlyConfigured):
                build_storages(True)

    def test_public_url_generation_is_offline_and_correct(self):
        with mock.patch.dict(os.environ, FAKE_SUPABASE_ENV):
            cfg = build_storages(True)
        with override_settings(STORAGES=cfg):
            storage = storages.create_storage(cfg["default"])
            url = storage.url("produtos/abc 123.png")
        self.assertEqual(
            url, "https://abcdefgh.supabase.co/storage/v1/object/public/produtos/produtos/abc%20123.png")
        self.assertNotIn("Signature", url)
        self.assertNotIn("FAKEKEY", url)


class CheckStorageCommandTests(SimpleTestCase):
    def test_check_storage_local(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            fake = FileSystemStorage(location=tmp, base_url="/media/")
            out = StringIO()
            with mock.patch("core.management.commands.check_storage.default_storage", fake):
                call_command("check_storage", stdout=out)
            self.assertIn("Upload OK", out.getvalue())
            self.assertIn("Remoção OK", out.getvalue())

    def test_check_storage_reports_failure(self):
        broken = mock.Mock()
        broken.save.side_effect = ConnectionError("sem rede")
        with mock.patch("core.management.commands.check_storage.default_storage", broken):
            with self.assertRaises(CommandError):
                call_command("check_storage", stdout=StringIO())


class ProdDatabaseConfigTests(SimpleTestCase):
    def test_pooler_url_parsing_and_ssl(self):
        env = {"PATH": os.environ["PATH"], "DJANGO_SETTINGS_MODULE": "config.settings.prod",
               "SECRET_KEY": "x" * 60, "ALLOWED_HOSTS": "example.com",
               "DATABASE_URL": "postgresql://postgres.abcdefgh:p%40ss%2Fw0rd@aws-0-sa-east-1.pooler.supabase.com:5432/postgres",
               **FAKE_SUPABASE_ENV}
        code = ("import django, json; django.setup(); from django.conf import settings as s; "
                "print(json.dumps({'db': s.DATABASES['default'], 'storage': s.STORAGES['default']['BACKEND'], "
                "'debug': s.DEBUG}, default=str))")
        result = subprocess.run([sys.executable, "-c", code], cwd=BASE_DIR, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        db = data["db"]
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(db["USER"], "postgres.abcdefgh")
        self.assertEqual(db["PASSWORD"], "p@ss/w0rd")  # senha com caracteres especiais decodificada
        self.assertEqual(db["HOST"], "aws-0-sa-east-1.pooler.supabase.com")
        self.assertEqual(db["OPTIONS"]["sslmode"], "require")
        self.assertEqual(data["storage"], "storages.backends.s3.S3Storage")
        self.assertFalse(data["debug"])
