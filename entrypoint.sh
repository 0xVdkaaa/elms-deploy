#!/bin/sh
# eLMS entrypoint: migrate (incl. seed data), harden accounts, run gunicorn.
set -e
python manage.py migrate --noinput
python manage.py ensure_admin
python manage.py ensure_demo_users
exec gunicorn eLMS.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 60
