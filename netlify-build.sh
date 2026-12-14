#!/usr/bin/env bash
# Build da versão estática no Netlify (veja netlify.toml).
set -o errexit

pip install "Django>=5.2,<5.3" "Pillow>=11.0" "python-dotenv>=1.0" "dj-database-url>=2.2" "whitenoise>=6.7"

# Chave só para o build (nada fica no ar rodando Django)
export SECRET_KEY="${SECRET_KEY:-$(python -c 'import secrets; print(secrets.token_urlsafe(50))')}"
export DEBUG=False
export SITE_URL="${URL:-http://localhost}"

python manage.py migrate --noinput
python manage.py seed_demo
python manage.py export_static --out dist --url "$SITE_URL"
