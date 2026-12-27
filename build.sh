#!/usr/bin/env bash
# Script de build do Render. Falha imediatamente em qualquer erro.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Opcional: cria o superusuário na primeira vez, se DJANGO_SUPERUSER_USERNAME,
# DJANGO_SUPERUSER_EMAIL e DJANGO_SUPERUSER_PASSWORD estiverem definidas no Render.
# REMOVA essas variáveis (principalmente a senha) do painel após o primeiro deploy.
if [[ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]]; then
  python manage.py createsuperuser --no-input || echo "Superusuário já existe (ok)."
fi
