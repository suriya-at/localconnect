#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --noinput

if [ "${BOOTSTRAP_ADMIN_ON_DEPLOY,,}" = "true" ]; then
    python manage.py provision_admin || true
fi
