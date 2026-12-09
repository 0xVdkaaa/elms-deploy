# eLMS — Dockerfile deploy-ready (salinan di college-deploy/pss/).
# Base image Python 3.12-slim (cocok dengan Django 4.2+ dan Pillow).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Default deploy satu-dyno: media dilayani Django, silk mati, DEBUG mati.
# Semua nilai ini bisa di-override lewat env di platform hosting.
ENV SERVE_MEDIA=1
ENV ENABLE_SILK=0
ENV DJANGO_DEBUG=0

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY . /app/

# Static admin dikumpulkan saat build (bukan saat runtime).
# Render TIDAK meng-inject env service ke Docker build, jadi collectstatic
# butuh SECRET_KEY dummy khusus build-time. Key asli dari env Render tetap
# dipakai saat runtime; dummy ini tidak pernah dipakai aplikasi berjalan.
RUN DJANGO_SECRET_KEY=dummy-build-only-not-for-runtime python manage.py collectstatic --noinput

EXPOSE 8000

# Entrypoint: migrate (termasuk seed data tanpa user), hapus user 'admin'
# legacy, buat superuser dari env bila diset, lalu jalankan gunicorn.
COPY entrypoint.sh /app/
RUN chmod +x /app/entrypoint.sh
CMD ["./entrypoint.sh"]
