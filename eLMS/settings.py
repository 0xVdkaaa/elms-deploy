"""eLMS settings — versi deploy-ready (salinan di college-deploy/pss/).

Perbedaan dari settings.py asli di ~/workspace/PSS-4702/eLMS_project_new:
- SECRET_KEY WAJIB dari env DJANGO_SECRET_KEY (bila tidak diset & DEBUG mati,
  aplikasi menolak start). Tidak ada lagi SECRET_KEY hardcode 'a71b'.
- DEBUG dari env DJANGO_DEBUG (default mati).
- ALLOWED_HOSTS dari env DJANGO_ALLOWED_HOSTS (koma, mis.
  "elms.0xvdkaaa.com,<host-platform>").
- CSRF_TRUSTED_ORIGINS dari env DJANGO_CSRF_TRUSTED_ORIGINS.
- WhiteNoise untuk static (admin + collectstatic).
- django-silk HANYA aktif bila env ENABLE_SILK=1 (default mati di produksi,
  supaya dashboard profiling /silk/ tidak bocor ke publik).
- Media (gambar course) hanya dilayani Django bila env SERVE_MEDIA=1
  (diatur di Dockerfile/Procfile untuk deploy satu-dyno).
"""
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name, default=False):
    return os.environ.get(name, "1" if default else "0").strip().lower() in ("1", "true", "yes")


def _env_list(name, default=""):
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


DEBUG = _env_bool("DJANGO_DEBUG", default=False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        # Dev lokal saja; jangan pernah dipakai dengan DEBUG=False.
        SECRET_KEY = "django-insecure-dev-only-change-me"
    else:
        raise ImproperlyConfigured(
            "DJANGO_SECRET_KEY belum diset. Set env DJANGO_SECRET_KEY "
            "dengan string acak yang kuat sebelum menjalankan di produksi."
        )

ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")
CSRF_TRUSTED_ORIGINS = _env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

SILK_ENABLED = _env_bool("ENABLE_SILK", default=False)
SERVE_MEDIA = _env_bool("SERVE_MEDIA", default=False)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # local app
    "coreapp",
    # Django Ninja + JWT (P8/P9)
    "ninja_simple_jwt",
]
if SILK_ENABLED:
    INSTALLED_APPS.append("silk")  # Profiling ORM (syarat UTS) — aktif bila ENABLE_SILK=1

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
if SILK_ENABLED:
    # Silk wajib di paling atas bila aktif.
    MIDDLEWARE.insert(0, "silk.middleware.SilkyMiddleware")

ROOT_URLCONF = "eLMS.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "coreapp" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "eLMS.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Di belakang proxy platform (Railway/Render/dll.) agar request https dikenali.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# PENGATURAN LOGIN & REDIRECT
LOGIN_REDIRECT_URL = "home"
LOGIN_URL = "login"

# JWT (P9, django-ninja-simple-jwt): pakai HS256 dengan SECRET_KEY Django
# supaya tidak butuh file kunci RSA (jwt-signing.pem) di repo / Render.
# Tanpa ini, obtain token gagal karena file kunci default tidak ada.
NINJA_SIMPLE_JWT = {
    "JWT_ALGORITHM": "HS256",
    "JWT_PRIVATE_KEY": SECRET_KEY,
    "JWT_PUBLIC_KEY": SECRET_KEY,
}
