"""
Configurações de produção (Render). Uso: DJANGO_SETTINGS_MODULE=config.settings.prod

Variáveis obrigatórias NÃO têm valor padrão: se faltar alguma, a aplicação
recusa-se a iniciar (ImproperlyConfigured) em vez de rodar de forma insegura.
"""

from .base import *  # noqa: F401,F403
from .base import build_storages, env

DEBUG = False  # nunca configurável em produção

SECRET_KEY = env("SECRET_KEY")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])  # opcional: domínio próprio
# O Render injeta automaticamente o hostname público do serviço.
_render_host = env("RENDER_EXTERNAL_HOSTNAME", default="")
if _render_host and _render_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_render_host)

CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
if _render_host:
    CSRF_TRUSTED_ORIGINS.append(f"https://{_render_host}")

# --- Banco: Supabase PostgreSQL (use a URL do pooler; ver .env.example) -------
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = env("DB_SSLMODE", default="require")
# (DB_SSLMODE só deve ser alterado para simular produção em um Postgres local sem SSL.)
# Necessário se usar o pooler em modo "transaction" (porta 6543).
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = env.bool("DB_DISABLE_SERVER_SIDE_CURSORS", default=False)

# --- Mídia: Supabase Storage (S3-compatível) ---------------------------------
STORAGES = build_storages(use_supabase=True)

# --- Segurança HTTPS ----------------------------------------------------------
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # Render termina o TLS
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SECURE_REDIRECT_EXEMPT = [r"^healthz/?$"]  # health check do Render usa HTTP interno
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=3600)  # aumente após validar
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
