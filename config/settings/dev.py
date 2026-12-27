"""Configurações de desenvolvimento local. Uso: DJANGO_SETTINGS_MODULE=config.settings.dev"""

from .base import *  # noqa: F401,F403
from .base import BASE_DIR, MIDDLEWARE, build_storages, env

DEBUG = env.bool("DEBUG", default=True)

# Chave descartável, válida SOMENTE localmente (nunca use em produção).
SECRET_KEY = env("SECRET_KEY", default="dev-only-insecure-key-do-not-use-in-production")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "[::1]", "testserver"])

# SQLite por padrão; para testar com Postgres, defina DATABASE_URL no .env.
DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}

# Por padrão usa disco local; defina USE_SUPABASE_STORAGE=True para testar o bucket.
STORAGES = build_storages(env.bool("USE_SUPABASE_STORAGE", default=False))

# Em dev o manifest do WhiteNoise não é necessário.
STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# O runserver já serve os estáticos em dev; evita aviso do WhiteNoise sem collectstatic.
MIDDLEWARE = [m for m in MIDDLEWARE if "whitenoise" not in m]  # noqa: F405
