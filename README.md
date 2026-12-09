# eLMS — deploy-ready (PSS-4702)

Django eLMS (Course, CourseMember, CourseContent, Comment) — salinan
deploy-ready dari `PSS-4702/eLMS_project_new/eLMS_project`.

- Live target: https://elms.0xvdkaaa.com/ (Render Free, Docker)
- `SECRET_KEY` wajib dari env `DJANGO_SECRET_KEY`, `DEBUG` default mati.
- Detail hardening + verifikasi lokal: lihat `DEPLOY.md`.
- Deploy: Render Blueprint (`render.yaml`) atau Web Service Docker manual.

- Seed data (course/dosen/mahasiswa) dibuat otomatis oleh migrasi
  `0002_seed_data` — repo ini TIDAK berisi file database. Tidak ada
  akun default: `admin` dihapus tiap boot; superuser hanya dari env
  `DJANGO_SUPERUSER_*` di Render (lihat `DEPLOY.md`).
