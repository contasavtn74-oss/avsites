#!/usr/bin/env bash
# Script de build usado pelo Render (e opcionalmente pelo Railway).
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput

# Cadastra os perfumes de demonstração apenas se SEED_DEMO=True
if [ "${SEED_DEMO:-False}" = "True" ]; then
  python manage.py seed_demo
fi

# Cria o login do dono automaticamente se as variáveis existirem
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  python manage.py createsuperuser --noinput --email "${DJANGO_SUPERUSER_EMAIL:-dono@selectperfumes.local}" || true
fi
