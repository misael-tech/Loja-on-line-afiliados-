"""
Configurações base do projeto (comuns a todos os ambientes).

Toda configuração variável vem de variáveis de ambiente (ver `.env.example`).
Nenhum segredo deve ser escrito neste arquivo.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
# Em desenvolvimento, lê o arquivo .env (ignorado pelo Git). Em produção (Render)
# as variáveis vêm do painel e o arquivo simplesmente não existe.
environ.Env.read_env(BASE_DIR / ".env")

# --- Identidade da loja (nome provisório, fácil de alterar via variável) -----
SITE_NAME = env("SITE_NAME", default="Achados da Vez")
SITE_TAGLINE = env("SITE_TAGLINE", default="Seleção de ofertas de várias lojas, num só lugar.")
SITE_CONTACT_EMAIL = env("SITE_CONTACT_EMAIL", default="")

# --- Aplicações ---------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "storages",
    "core",
    "catalog",
    "tracking",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site",
            ],
        },
    },
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Internacionalização ------------------------------------------------------
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Arquivos estáticos (WhiteNoise) -----------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# --- Mídia (uploads de imagens de produtos) ----------------------------------
# Padrão: disco local (apenas desenvolvimento). Em produção, o `prod.py` troca
# para o Supabase Storage via API S3-compatível (ver `build_storages`).
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


def build_storages(use_supabase: bool) -> dict:
    """Monta o dict STORAGES. Com `use_supabase=True` exige as variáveis SUPABASE_*."""
    if use_supabase:
        public_url = env("SUPABASE_PUBLIC_MEDIA_URL").rstrip("/")
        # django-storages monta a URL como https://<custom_domain>/<arquivo>;
        # o caminho público do bucket do Supabase faz parte desse "domínio".
        custom_domain = public_url.split("://", 1)[-1]
        default = {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": env("SUPABASE_BUCKET"),
                "endpoint_url": env("SUPABASE_S3_ENDPOINT"),
                "region_name": env("SUPABASE_S3_REGION"),
                "access_key": env("SUPABASE_S3_ACCESS_KEY_ID"),
                "secret_key": env("SUPABASE_S3_SECRET_ACCESS_KEY"),
                "custom_domain": custom_domain,
                "url_protocol": "https:",
                "querystring_auth": False,  # bucket público para leitura
                "file_overwrite": False,  # nunca sobrescreve imagem existente
                "default_acl": None,  # Supabase não usa ACLs S3
                "signature_version": "s3v4",
                "addressing_style": "path",
                "object_parameters": {"CacheControl": "public, max-age=31536000"},
            },
        }
    else:
        default = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
    return {
        "default": default,
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
