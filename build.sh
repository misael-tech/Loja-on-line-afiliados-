#!/usr/bin/env bash
# Script de build do Render. Falha imediatamente em qualquer erro.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
# Supabase: ativa RLS nas tabelas do Django para que a API pública (anon key) não as exponha.
python manage.py enable_rls

# Opcional: cria o superusuário na primeira vez, se DJANGO_SUPERUSER_USERNAME,
# DJANGO_SUPERUSER_EMAIL e DJANGO_SUPERUSER_PASSWORD estiverem definidas no Render.
# REMOVA essas variáveis (principalmente a senha) do painel após o primeiro deploy.
if [[ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]]; then
  python manage.py createsuperuser --no-input || echo "Superusuário já existe (ok)."
fi
