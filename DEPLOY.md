# eLMS — Deploy PSS-4702 (langkah 3 dari 3)

- **Status: BLOKIR — belum live.** Bukan karena app-nya, tapi karena semua jalur
  hosting butuh akun/signup yang belum ada (detail di bawah). App sudah
  **deploy-ready + teruji lokal**.
- **Target URL (bila hosting sudah ada):** https://elms.0xvdkaaa.com/
- **Direktori deploy:** `~/workspace/college-deploy/pss/` (salinan proyek)
- **Sumber asli:** `~/workspace/PSS-4702/eLMS_project_new/eLMS_project`
  (repo asli TIDAK diubah — `git status` PSS-4702 bersih)
- **Tanggal kerja:** 9 Des 2026, ~08:20–08:25 WIB

## Audit (yang ditemukan)

- Django 4.2, Pillow, django-silk. Auth standar Django (`LoginView`,
  grup `Dosen` / `Mahasiswa`). Superuser dialihkan dari home ke `/admin/`.
- Rute: `/` (home), `/login/`, `/logout/`, `/api/course-stat/`,
  `/course/<id>/`, `/course/<id>/enroll/` (POST, login), `/course/<id>/add-materi/`
  (dosen pemilik course), `/admin/`, `/silk/` (profiling).
- DB seed `db.sqlite3` (13 MB): 3 user, 4 course, 3 enrollment, 2 materi,
  4 dosen, 1 mahasiswa. User seed (username saja, password tidak dicatat di
  sini — Tina yang tahu): `admin` (superuser), `rizqyadp`
  (rizqyadp08@gmail.com), `ajib` (ajib.susanto@dsn.dinus.ac.id).
  > UPDATE 9 Des 2026: file `db.sqlite3` ini DIHAPUS dari repo (bocor di
  > repo publik — berisi hash password, termasuk `admin`/`admin`).
  > Seed data (4 course, 4 dosen, 1 mahasiswa, 2 materi, grup Dosen /
  > Mahasiswa) kini dibuat migrasi `coreapp/migrations/0002_seed_data.py`
  > TANPA user. Akun `admin` dihapus otomatis tiap boot (`ensure_admin`);
  > superuser baru hanya dari env `DJANGO_SUPERUSER_USERNAME` /
  > `DJANGO_SUPERUSER_EMAIL` / `DJANGO_SUPERUSER_PASSWORD` di Render.
- Template pakai Bootstrap CDN, tanpa file static lokal (selain static admin).
- Kejanggalan kecil (tidak diperbaiki, di luar cakupan): nav di `base.html`
  menautkan `/users/` dan `/courses/` padahal rute itu tidak ada → 404.
  Template `all_courses.html`, `all_users.html`, `mahasiswa_list.html` tidak
  terpakai. `/course/<id>/` yang tidak ada → 404 (benar).
- Dockerfile asli tidak punya CMD; compose menjalankan `runserver` di port 8001.

## Hardening yang sudah dilakukan (hanya di salinan deploy)

- `eLMS/settings.py` ditulis ulang:
  - `SECRET_KEY` wajib dari env `DJANGO_SECRET_KEY`; bila kosong & DEBUG mati,
    aplikasi menolak start (`ImproperlyConfigured`) — teruji.
    Tidak ada lagi `'a71b'` hardcode.
  - `DEBUG` dari env `DJANGO_DEBUG` (default mati).
  - `ALLOWED_HOSTS` dari env `DJANGO_ALLOWED_HOSTS`.
  - `CSRF_TRUSTED_ORIGINS` dari env (wajib isi `https://elms.0xvdkaaa.com`
    supaya form login/enroll tidak ditolak CSRF).
  - WhiteNoise untuk static + `CompressedManifestStaticFilesStorage`.
  - `django-silk` HANYA aktif bila `ENABLE_SILK=1` (default mati → `/silk/`
    404 di produksi, tidak bocor ke publik).
  - `SECURE_PROXY_SSL_HEADER` + cookie secure saat DEBUG mati.
- `eLMS/urls.py`: rute `/silk/` digating `SILK_ENABLED`; media dilayani via
  `re_path` eksplisit bila `SERVE_MEDIA=1` (helper Django `static()` ternyata
  no-op saat `DEBUG=False` — ini sempat bikin gambar course 404 saat uji,
  sudah diperbaiki dan terverifikasi 200).
- `requirements.txt`: + `gunicorn`, `whitenoise`; Django dipin `<5.0`.
- `Dockerfile` baru: Python 3.12-slim, `collectstatic` saat build,
  `CMD` = `migrate` + `gunicorn ... --bind 0.0.0.0:${PORT:-8000}`.
- Baru: `Procfile` (Railway/Render non-Docker), `.dockerignore`, `.env.example`.
  `.dockerignore` awalnya SENGAJA tidak mengecualikan `db.sqlite3` supaya
  deploy pertama langsung berisi seed — sudah diubah 9 Des 2026:
  `db.sqlite3` kini di-ignore (bocor) dan seed diganti migrasi 0002.
- `.env` berisi secret TIDAK dibuat/di-commit di mana pun. Secret key uji
  hanya hidup di shell saat testing, tidak tertulis di file/log.

## Verifikasi lokal (venv `.venv`, Django 4.2.30, gunicorn 27.0.1, DEBUG=0)

| Cek | Hasil |
|---|---|
| `manage.py check` | no issues |
| `collectstatic` | 125 file → `staticfiles/` |
| Tanpa `DJANGO_SECRET_KEY` + DEBUG=0 | menolak start (sesuai desain) |
| `GET /` | 200, daftar 4 course tampil |
| `GET /login/` | 200, form username/password + CSRF |
| `GET /course/1/`, `/course/4/` | 200 |
| `GET /course/99/` | 404 (benar) |
| `GET /admin/login/` | 200 |
| `GET /api/course-stat/` | 200, 4 label + data `[1,1,1,0]` |
| `GET /silk/` (silk mati) | 404 (benar) |
| `GET /media/courses/PSK_logo.jpg` | 200; PDF materi 200; `/static/admin/css/base.css` 200 |
| Login POST (user demo sementara `demotina`, grup Mahasiswa) | 302 → `/`, lalu `/admin/` 200 (superuser dialihkan — sesuai `views.py`) |
| Setelah uji: DB salinan di-reset ke seed asli | user kembali 3 (`admin`, `ajib`, `rizqyadp`), course 4; `GET /` 200 lagi |

Jalankan ulang uji lokal:

```bash
cd ~/workspace/college-deploy/pss
export DJANGO_SECRET_KEY="$(.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))")"
export DJANGO_DEBUG=0 DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost SERVE_MEDIA=1 ENABLE_SILK=0
.venv/bin/python manage.py check
.venv/bin/gunicorn eLMS.wsgi:application --bind 127.0.0.1:8001 --workers 1
# lalu curl http://127.0.0.1:8001/
```

## Kenapa belum live — jalur hosting yang dicek

| Opsi | Bisa dari VM ini tanpa akun baru? | Keterangan |
|---|---|---|
| **Cloudflare Workers** | Tidak — Django tidak bisa jalan sebagai Worker statis | Sudah pasti tertutup. |
| **Cloudflare Tunnel** (gunicorn di VM ini → `elms.0xvdkaaa.com`) | **Dicoba, GAGAL di izin token** | `POST /accounts/.../cfd_tunnel` → `{"success":false,"errors":[{"code":10000,"message":"Authentication error"}]}`. Token Cloudflare yang ada bisa list tunnel (0 tunnel) dan edit DNS, tapi **tidak punya izin Cloudflare Tunnel Write**. Perlu token baru dengan izin itu, atau Tina membuat tunnel dari dashboard Cloudflare (lihat "Yang dibutuhkan dari Tina"). |
| **Railway** | Tidak — butuh akun | Paling cocok untuk Django ini (Dockerfile sudah siap, env var mudah, custom domain gampang). Perlu signup + hubungkan GitHub. Ada biaya/langganan (cek harga saat daftar — tidak dicantumkan di sini karena berubah). |
| **Render** | Tidak — butuh akun | Cocok juga (Docker atau `Procfile` + `render.yaml` belum dibuat — tinggal dibuat saat akun ada). Free tier historically tidur saat idle (cek ketentuan saat daftar). |
| **Fly.io** | Tidak — butuh akun + kartu | `flyctl` tidak terinstall, perlu `fly auth` via browser. |
| **PythonAnywhere** | Tidak — butuh akun | Khusus Django, tapi free tier tidak mendukung custom domain (cek ketentuan saat daftar). |
| **Vercel** | Tidak — konektor belum tersambung | Konektor Vercel ada di `/opt/hatch/connectors/vercel/` tapi `vercel status` = `not_connected`. Selain itu Django di Vercel itu serverless + filesystem read-only → SQLite tidak bisa ditulis (enroll/upload materi gagal). **Tidak direkomendasikan.** |
| GitHub | `gh` sedang logged out | Push repo saja tidak menyelesaikan hosting. |

Tidak ada akun hosting yang terhubung, tidak ada CLI `railway`/`flyctl`/
`render`, dan tidak ada token hosting tersimpan. Sesuai aturan tugas:
**tidak dibuat akun baru, tidak diisi form signup, tidak ada langganan.**

## Yang dibutuhkan dari Tina (pilih SATU)

**Opsi A — Railway (direkomendasikan, ~10 menit):**
1. Buat akun Railway (pakai GitHub) dan beri tahu Alex sudah selesai —
   atau, bila mau, login GitHub di browser agar Alex bisa bantu dari sana.
2. Setelah itu Alex yang deploy: buat project dari `college-deploy/pss/`
   (atau push dulu ke repo GitHub PSS-4702), set env:
   `DJANGO_SECRET_KEY=<acak kuat, dibuat Alex>`,
   `DJANGO_ALLOWED_HOSTS=elms.0xvdkaaa.com,<host-railway>`,
   `DJANGO_CSRF_TRUSTED_ORIGINS=https://elms.0xvdkaaa.com`,
   `SERVE_MEDIA=1`, `ENABLE_SILK=0`, `DJANGO_DEBUG=0`.
3. Alex buatkan DNS CNAME `elms` → host Railway (via API Cloudflare, seperti
   Velora/PSK) lalu verifikasi live.

**Opsi B — Cloudflare Tunnel (gratis, tanpa hosting baru, tapi VM ini harus
terus jalan):**
1. Tina buka Cloudflare Dashboard → Zero Trust → Networks → Tunnels →
   Create tunnel → beri nama `elms-0xvdkaaa` → salin **tunnel token**
   (string `eyJ...`) dan kirim ke Alex lewat secure store / chat.
   ATAU: beri Alex akses dashboard Cloudflare dari Chrome (seperti tawaran
   Tina sebelumnya) supaya Alex yang membuat tunnel-nya.
2. Alex install `cloudflared`, jalankan tunnel + gunicorn di VM ini,
   buatkan DNS `elms.0xvdkaaa.com`, dan pasang watchdog agar keduanya
   hidup lagi bila VM restart.
3. Catatan: eLMS mati bila VM ini mati/restart sebelum watchdog jalan.

**Opsi C — Render (mirip A):** buat akun Render, Alex deploy dari
`Dockerfile`/`Procfile`, env sama seperti A, lalu DNS CNAME.

## Alternatif presentasi tanpa hosting (bisa hari ini juga)

1. **Jalan lokal + screen share:** `python manage.py runserver` di laptop
   Tina (atau di VM ini), buka `http://127.0.0.1:8000/`, share screen saat
   presentasi. Semua fitur (login, enroll, upload materi, admin) jalan.
2. **Rekam demo:** jalan lokal sambil rekam layar (alurnya sudah teruji:
   home → login → course detail → enroll → admin).
3. **Screenshot alur** dari uji lokal di atas sebagai cadangan bila demo
   live gagal.

## Caveat bila sudah live nanti

- **SQLite ephemeral:** di Railway/Render/Fly tanpa volume, data (course baru,
  enrollment, upload) hilang saat redeploy/restart. Untuk presentasi ini
  tidak masalah (seed ikut di image); untuk pemakaian nyata perlu Postgres
  atau volume persisten.
- **Tidak ada auth server-side tambahan:** siapa pun bisa daftar? — tidak ada
  halaman register publik; login memakai akun Django yang ada. Tapi halaman
  home/course bisa dilihat tamu (by design app asli).
- **Upload materi** oleh dosen menulis ke `media/` di dalam container —
  hilang saat restart (lihat poin SQLite).
- Akun demo untuk presentasi: pakai user seed `rizqyadp` / `ajib` (password
  milik Tina), atau buat superuser baru di host (`python manage.py
  createsuperuser`) setelah deploy.

## Update 11 Des 2026 — PSS P8–P11 + akun demo via env (Tina: "gas semuanya")

- **REST API (P8)** — Django Ninja di `coreapp/api.py`, mount `/api/`, docs
  interaktif `/api/docs`. CRUD `/api/courses`, `/api/members`, `/api/users/me`.
- **JWT (P9)** — `django-ninja-simple-jwt`, router `/api/auth` (sign-in,
  token-refresh, sign-out). Semua tulis (POST/PUT/DELETE) butuh `HttpJwtAuth`.
- **Throttling/pagination/filtering (P10)** — anon 10/menit, pagination 5 data,
  filter/search + sorting di `/api/courses/browse`, plus halaman HTML
  `/courses/` (search/sort/pagination), `/users/`, `/statistik/`.
- **Model + testing (P11)** — `Course.max_students`, `CourseMember.roles`,
  model `Enrollment` + validasi kuota; migrasi `0003`; 15 test hijau
  (`python manage.py test`).
- **Akun demo — PENTING, cara baru:** `db.sqlite3` SUDAH TIDAK ada di repo
  (dihapus 9 Des 2026, bocor) dan TIDAK dikembalikan. Akun demo dibuat tiap
  boot oleh `coreapp/management/commands/ensure_demo_users.py` (dijalankan
  entrypoint setelah `ensure_admin`) dari HASH password di env var Render:
  `DEMO_ADMIN_PASSWORD_HASH` (user `admin`, staff+superuser),
  `DEMO_AJIB_PASSWORD_HASH` (user `ajib`, staff),
  `DEMO_RIZQYADP_PASSWORD_HASH` (user `rizqyadp`, mahasiswa).
  Nilai env var adalah hash Django lengkap (`pbkdf2_sha256$...`), BUKAN
  password plaintext — jangan tulis nilainya di repo/chat/file. Tanpa ketiga
  env var ini, aplikasi tetap jalan tapi akun demo tidak ada. Hash-nya
  dipegang pemilik repo; set di Render → Environment, lalu redeploy.
  Perintah ini TIDAK PERNAH menurunkan flag: `rizqyadp` mempertahankan
  status staff/superuser yang sudah ada (mis. bila ia superuser dari
  `DJANGO_SUPERUSER_*`).
