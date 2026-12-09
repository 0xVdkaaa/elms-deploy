"""Seed data for a fresh database (replaces the old committed db.sqlite3).

Creates the 4 dosen, 1 mahasiswa, 4 courses, 2 course contents and the
Dosen/Mahasiswa groups. Contains NO users: accounts are created only via
the admin UI or the `ensure_admin` command (superuser from env vars).
Idempotent: only seeds when the tables are empty.
"""

from django.db import migrations


DOSEN = [{'nidn': '0615127404', 'nama': 'Ajib Susanto, M.Kom', 'email': 'ajib.susanto@dsn.dinus.ac.id', 'fakultas': 'Ilmu Komputer', 'prodi': 'Teknik Informatika'}, {'nidn': '0605127601', 'nama': 'L. Budi Handoko, M.Kom', 'email': 'handoko@dsn.dinus.ac.id', 'fakultas': 'Ilmu Komputer', 'prodi': 'Teknik Informatika'}, {'nidn': '0629049401', 'nama': 'Muhammad Syaifur Rohman, M.CS', 'email': 'syaifur@dsn.dinus.ac.id', 'fakultas': 'Ilmu Komputer', 'prodi': 'Teknik Informatika'}, {'nidn': '0606107401', 'nama': 'Yani Parti Astuti, S.Si, M.Kom', 'email': 'yanipartiastuti@dsn.dinus.ac.id', 'fakultas': 'Ilmu Komputer', 'prodi': 'Teknik Informatika'}]


MAHASISWA = [{'nim': 'A11.2020.13139', 'nama': 'Rizqy Akbar Dinul Putra', 'angkatan': '2020', 'fakultas': 'Ilmu Komputer', 'prodi': 'Teknik Informatika'}]


COURSES = [{'name': 'Pemograman Sisi Server', 'description': 'Server Side Scripting\r\n\r\n▪ Teknik pengkodean yang melibatkan web server untuk memproses permintaan\r\npengunjung.\r\n▪ Proses ini bertujuan agar lalu lintas data selalu tersedia ketika mereka\r\nmenjelajahi internet.', 'price': 250000, 'image': 'courses/PSS_logo_K75sBWK.jpg', 'teacher_id': 1}, {'name': 'Sistem Operasi', 'description': 'Sistem operasi (Operating System atau OS) adalah perangkat lunak inti yang bertugas mengelola seluruh sumber daya perangkat keras dan perangkat lunak komputer, sekaligus menjadi jembatan penghubung antara pengguna dan mesin', 'price': 150000, 'image': 'courses/Logo_SO_T99Yovu.jpeg', 'teacher_id': 2}, {'name': 'Pemograman Sisi Klien', 'description': 'Pemrograman sisi klien (client-side programming) adalah metode pengembangan web di mana kode atau skrip dijalankan langsung di peramban web (browser) pengguna di perangkat mereka, bukan di server.', 'price': 350000, 'image': 'courses/PSK_logo.jpg', 'teacher_id': 3}, {'name': 'Kerja Praktek', 'description': 'Secara umum, kerja praktek dapat diartikan sebagai bentuk pembelajaran berbasis pengalaman (experiential learning), di mana mahasiswa dituntut untuk mengintegrasikan teori yang diperoleh di kelas dengan praktik langsung di lapangan.', 'price': 100000, 'image': 'courses/Kerja_Praktek_logo.png', 'teacher_id': 4}]


CONTENTS = [{'title': 'Pengenalan Backend  Programming', 'file': 'contents/Pengenalan_Backend_Prog.pdf', 'course_id': 1}, {'title': 'Pemrograman Sisi Server Pengenalan Django', 'file': 'contents/5_Pemrograman-Sisi-Server-Pengenalan-Django.pdf', 'course_id': 1}]


def seed_forward(apps, schema_editor):
    Dosen = apps.get_model("coreapp", "Dosen")
    Mahasiswa = apps.get_model("coreapp", "Mahasiswa")
    Course = apps.get_model("coreapp", "Course")
    CourseContent = apps.get_model("coreapp", "CourseContent")
    Group = apps.get_model("auth", "Group")

    Group.objects.get_or_create(name="Dosen")
    Group.objects.get_or_create(name="Mahasiswa")

    if not Dosen.objects.exists():
        for d in DOSEN:
            Dosen.objects.create(**d)

    if not Mahasiswa.objects.exists():
        for m in MAHASISWA:
            Mahasiswa.objects.create(**m)

    if not Course.objects.exists():
        teachers = {d["nidn"]: Dosen.objects.get(nidn=d["nidn"]) for d in DOSEN}
        nidn_by_id = {1: "0615127404", 2: "0605127601", 3: "0629049401", 4: "0606107401"}
        for c in COURSES:
            Course.objects.create(
                name=c["name"],
                description=c["description"],
                price=c["price"],
                image=c["image"],
                teacher=teachers[nidn_by_id[c["teacher_id"]]],
            )

    if not CourseContent.objects.exists():
        for cc in CONTENTS:
            CourseContent.objects.create(
                title=cc["title"],
                file=cc["file"],
                course=Course.objects.get(id=cc["course_id"]),
            )


def seed_reverse(apps, schema_editor):
    CourseContent = apps.get_model("coreapp", "CourseContent")
    Course = apps.get_model("coreapp", "Course")
    Mahasiswa = apps.get_model("coreapp", "Mahasiswa")
    Dosen = apps.get_model("coreapp", "Dosen")
    CourseContent.objects.filter(title__in=[c["title"] for c in CONTENTS]).delete()
    Course.objects.filter(name__in=[c["name"] for c in COURSES]).delete()
    Mahasiswa.objects.filter(nim__in=[m["nim"] for m in MAHASISWA]).delete()
    Dosen.objects.filter(nidn__in=[d["nidn"] for d in DOSEN]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("coreapp", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_forward, seed_reverse),
    ]
