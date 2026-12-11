from django.contrib import admin
from django.urls import path, include, re_path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve as static_serve
from coreapp.api import api

urlpatterns = [
    # Begal rute logout admin
    path('admin/logout/', auth_views.LogoutView.as_view(next_page='home')),
    path('admin/', admin.site.urls),

    # Sambungan ke rute aplikasi lu
    path('', include('coreapp.urls')),

    # REST API Django Ninja (P8) + JWT auth (P9) — docs di /api/docs.
    # Diletakkan setelah include coreapp agar /api/course-stat/ lama
    # tetap dilayani view lama, bukan 404 dari Ninja.
    path('api/', api.urls),
]

# Dashboard profiling Django Silk — hanya bila ENABLE_SILK=1 (default mati
# di produksi, supaya tidak bocor ke publik).
if settings.SILK_ENABLED:
    urlpatterns.insert(1, path('silk/', include('silk.urls', namespace='silk')))

# --- TAMBAHAN WAJIB BUAT NAMPILIN GAMBAR ---
# static() Django adalah no-op saat DEBUG=False, jadi untuk produksi
# satu-dyno pakai re_path eksplisit ke django.views.static.serve bila
# SERVE_MEDIA=1 (diatur di Dockerfile). Untuk beban besar, pindahkan media
# ke object storage / CDN.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", static_serve, {"document_root": settings.MEDIA_ROOT}),
    ]
