"""Tests P11 — port dari simplelms/code/core/tests.py, diadaptasi ke eLMS.

Adaptasi utama:
- eLMS Course.teacher menunjuk ke model Dosen (bukan User).
- eLMS Course.__str__ mengembalikan nama saja (bukan "nama : harga").
- eLMS CourseMember punya field `course`/`user`/`roles`
  (bukan `course_id`/`user_id` seperti simplelms).
- eLMS CourseContent punya field `course`/`title`/`file`
  (bukan `course_id`/`name`/`description`); __str__ = title.
- eLMS Course punya `max_students` (kuota) dan model Enrollment
  (unique course+student, ditolak bila kuota penuh).
"""
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from .models import Course, CourseMember, CourseContent, Enrollment, Dosen


def make_dosen(nidn='001', nama='Dosen Satu'):
    return Dosen.objects.create(
        nidn=nidn, nama=nama, fakultas='FIK', prodi='TI')


class CourseModelTest(TestCase):
    def setUp(self):
        self.teacher = make_dosen()
        self.course = Course.objects.create(
            name="Pemrograman Django",
            description="Belajar Django",
            price=150000,
            teacher=self.teacher
        )

    def test_course_creation(self):
        course = Course.objects.get(name="Pemrograman Django")
        self.assertEqual(course.price, 150000)
        self.assertEqual(course.teacher.nama, 'Dosen Satu')
        self.assertEqual(str(course), course.name)


class CourseMemberModelTest(TestCase):
    def setUp(self):
        self.teacher = make_dosen()
        self.student = User.objects.create(username='student1')
        self.course = Course.objects.create(
            name="Pemrograman Django", teacher=self.teacher)

    def test_course_member_creation(self):
        member = CourseMember.objects.create(
            course=self.course, user=self.student, roles='std')
        self.assertEqual(member.user.username, 'student1')
        self.assertEqual(member.roles, 'std')


class CourseContentModelTest(TestCase):
    def setUp(self):
        self.teacher = make_dosen()
        self.course = Course.objects.create(
            name="Pemrograman Django", teacher=self.teacher)

    def test_course_content_creation(self):
        content = CourseContent.objects.create(
            title="Pengenalan Django",
            course=self.course,
        )
        self.assertEqual(content.course.name, "Pemrograman Django")
        self.assertEqual(content.title, "Pengenalan Django")
        self.assertEqual(str(content), content.title)


class CourseQueryTest(TestCase):
    def setUp(self):
        self.teacher1 = make_dosen('001', 'Dosen Satu')
        self.teacher2 = make_dosen('002', 'Dosen Dua')
        Course.objects.create(name="Django", teacher=self.teacher1)
        Course.objects.create(name="Flask", teacher=self.teacher2)

    def test_course_retrieval_by_teacher(self):
        courses = Course.objects.filter(teacher=self.teacher1)
        self.assertEqual(courses.count(), 1)
        self.assertEqual(courses.first().name, "Django")


class CourseValidationTest(TestCase):
    def setUp(self):
        self.teacher = make_dosen()

    def test_invalid_price(self):
        # Course dengan harga negatif tetap tersimpan (belum ada validasi harga)
        course = Course(
            name="Pemrograman Django",
            description="Belajar Django",
            price=-10000,
            teacher=self.teacher
        )
        course.save()
        retrieved_course = Course.objects.get(pk=course.pk)
        self.assertEqual(retrieved_course.price, -10000)
        print("Test passed: Course allows negative prices")

    def test_empty_name(self):
        course = Course(
            name="",
            description="Belajar Django",
            price=100000,
            teacher=self.teacher
        )
        with self.assertRaises(ValidationError):
            course.full_clean()


class CourseFilteringTest(TestCase):
    def setUp(self):
        self.teacher = make_dosen()
        Course.objects.create(name="Kursus 1", price=100000,
                              teacher=self.teacher)
        Course.objects.create(name="Kursus 2", price=200000,
                              teacher=self.teacher)
        Course.objects.create(name="Kursus 3", price=300000,
                              teacher=self.teacher)

    def test_filter_courses_by_price(self):
        # NOTE: seed data (migrasi 0002_seed_data) juga berisi course, jadi
        # batasi ke course buatan test ini saja.
        affordable_courses = Course.objects.filter(
            price__lt=200000, name__startswith="Kursus")
        self.assertEqual(affordable_courses.count(), 1)
        self.assertEqual(affordable_courses.first().name, "Kursus 1")


class EnrollmentTestCase(TestCase):
    def setUp(self):
        self.teacher = make_dosen()
        self.student = User.objects.create(username='student1')
        self.course = Course.objects.create(
            name="Pemrograman Python",
            description="Kursus Python tingkat dasar",
            price=50000,
            teacher=self.teacher
        )

    def test_enrollment_success(self):
        enrollment = Enrollment.objects.create(
            course=self.course,
            student=self.student,
            status='paid'
        )
        self.assertEqual(enrollment.course.name, "Pemrograman Python")
        self.assertEqual(enrollment.student.username, "student1")
        self.assertEqual(enrollment.status, 'paid')

    def test_duplicate_enrollment(self):
        Enrollment.objects.create(
            course=self.course,
            student=self.student,
            status='paid'
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(
                    course=self.course,
                    student=self.student,
                    status='pending'
                )

    def test_course_full(self):
        # Kuota course diatur menjadi 1 siswa
        self.course.max_students = 1
        self.course.save()
        enrollment1 = Enrollment.objects.create(
            course=self.course,
            student=self.student,
            status='paid'
        )
        self.assertEqual(enrollment1.student, self.student)
        student2 = User.objects.create(username='student2')
        enrollment2 = Enrollment(
            course=self.course,
            student=student2,
            status='paid'
        )
        try:
            enrollment2.save()
            self.fail("Should raise an exception when course is full")
        except Exception:
            pass


class ApiTestCase(TestCase):
    """Smoke test API Ninja (P8/P9/P10): baca publik, tulis butuh JWT,
    browse ter-paginasi."""

    def setUp(self):
        self.client = Client()
        self.teacher = make_dosen()
        self.course = Course.objects.create(
            name="Pemrograman Django", price=100000,
            teacher=self.teacher)

    def test_list_courses_public(self):
        resp = self.client.get('/api/courses')
        self.assertEqual(resp.status_code, 200)
        # NOTE: seed data (migrasi 0002_seed_data) juga berisi course.
        names = [c['name'] for c in resp.json()]
        self.assertIn("Pemrograman Django", names)

    def test_create_course_requires_jwt(self):
        resp = self.client.post(
            '/api/courses',
            data='{"name": "Baru", "teacher_id": %d}' % self.teacher.id,
            content_type='application/json')
        self.assertEqual(resp.status_code, 401)

    def _token_for(self, username, is_staff=False):
        from ninja_simple_jwt.jwt.token_operations import get_access_token_for_user
        user = User.objects.create(username=username, is_staff=is_staff)
        token, _ = get_access_token_for_user(user)
        return token

    def test_create_course_with_jwt(self):
        # Akun staf (admin/dosen) boleh menulis (P9 + cek peran staf).
        token = self._token_for('apitest', is_staff=True)
        resp = self.client.post(
            '/api/courses',
            data='{"name": "Baru", "teacher_id": %d}' % self.teacher.id,
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()['name'], "Baru")

    def test_create_course_student_forbidden(self):
        # Token mahasiswa (bukan staf) ditolak 403 — perbaikan 11 Des 2026.
        token = self._token_for('mahasiswa1', is_staff=False)
        resp = self.client.post(
            '/api/courses',
            data='{"name": "Baru", "teacher_id": %d}' % self.teacher.id,
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(Course.objects.filter(name="Baru").exists())

    def test_update_course_student_forbidden(self):
        token = self._token_for('mahasiswa1', is_staff=False)
        resp = self.client.put(
            '/api/courses/%d' % self.course.id,
            data='{"name": "Diubah", "teacher_id": %d}' % self.teacher.id,
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(
            Course.objects.get(pk=self.course.id).name,
            "Pemrograman Django")

    def test_delete_course_student_forbidden(self):
        token = self._token_for('mahasiswa1', is_staff=False)
        resp = self.client.delete(
            '/api/courses/%d' % self.course.id,
            HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Course.objects.filter(pk=self.course.id).exists())

    def test_delete_course_staff_allowed(self):
        token = self._token_for('stafhapus', is_staff=True)
        resp = self.client.delete(
            '/api/courses/%d' % self.course.id,
            HTTP_AUTHORIZATION='Bearer ' + token)
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Course.objects.filter(pk=self.course.id).exists())

    def test_browse_pagination(self):
        # NOTE: seed data (migrasi 0002_seed_data) juga berisi course, jadi
        # cari course test ini lewat parameter search.
        resp = self.client.get('/api/courses/browse?search=Pemrograman Django')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        # PageNumberPagination: {'items': [...], 'count': N}
        self.assertIn('items', body)
        self.assertEqual(body['count'], 1)
        self.assertEqual(body['items'][0]['name'], "Pemrograman Django")

    def test_users_me_requires_jwt(self):
        resp = self.client.get('/api/users/me')
        self.assertEqual(resp.status_code, 401)


class DosenListPageTest(TestCase):
    def test_dosen_list_shows_seeded_dosen(self):
        # Seed migrasi 0002 sudah berisi 4 dosen (Ajib, Budi, Syaifur, Yani).
        resp = self.client.get('/dosen/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ajib Susanto")
        self.assertContains(resp, "Yani Parti Astuti")
        self.assertContains(resp, "0615127404")


class DemoUsersGroupTest(TestCase):
    def test_demo_users_get_groups(self):
        # ensure_demo_users harus memasukkan ajib ke grup Dosen dan
        # rizqyadp ke grup Mahasiswa (tombol daftar hanya muncul untuk
        # anggota grup Mahasiswa). Pakai hash asli dari make_password.
        import os
        from unittest import mock
        from django.contrib.auth.hashers import make_password
        from django.core.management import call_command
        env = {
            "DEMO_ADMIN_PASSWORD_HASH": make_password("x"),
            "DEMO_AJIB_PASSWORD_HASH": make_password("x"),
            "DEMO_RIZQYADP_PASSWORD_HASH": make_password("x"),
        }
        with mock.patch.dict(os.environ, env):
            call_command("ensure_demo_users")
        ajib = User.objects.get(username="ajib")
        rizqyadp = User.objects.get(username="rizqyadp")
        self.assertTrue(ajib.groups.filter(name="Dosen").exists())
        self.assertTrue(rizqyadp.groups.filter(name="Mahasiswa").exists())
        self.assertFalse(
            User.objects.get(username="admin").groups.exists())
