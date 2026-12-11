"""REST API eLMS (P8 REST API, P9 JWT, P10 throttling/pagination/filter).

Port + adaptasi dari simplelms/code/core/api.py. Perbedaan utama:
- eLMS Course.teacher menunjuk ke model Dosen (bukan User), jadi
  teacher_id di schema adalah id Dosen.
- eLMS CourseMember punya field `roles` (std/ast) dan field FK bernama
  `course`/`user` (bukan `course_id`/`user_id`).
- eLMS Course punya `max_students` (kuota, P11).
- Endpoint tulis (POST/PUT/DELETE) dilindungi JWT (HttpJwtAuth) +
  cek peran staf (StaffJwtAuth): hanya user staff (admin/dosen) yang
  boleh menulis; token mahasiswa (is_staff=False) ditolak 403.
  Endpoint baca tetap publik.
"""
from typing import List, Optional

from ninja import NinjaAPI, Schema, Field, FilterSchema, Query
from ninja.errors import HttpError
from ninja.pagination import paginate, PageNumberPagination
from ninja.throttling import AnonRateThrottle
from django.shortcuts import get_object_or_404
from .models import Course, CourseMember, Dosen
from ninja_simple_jwt.auth.views.api import web_auth_router
from ninja_simple_jwt.auth.ninja_auth import HttpJwtAuth

api = NinjaAPI(title="eLMS API", version="1.0.0",
               description="REST API untuk eLMS (Django Ninja)")

api.add_router("/auth", web_auth_router)


class StaffJwtAuth(HttpJwtAuth):
    """JWT + cek peran staf (P9, perbaikan 11 Des 2026): hanya user
    staff (admin/dosen) yang boleh menulis. Token valid milik mahasiswa
    (is_staff=False) ditolak 403; token tak valid/tak ada tetap 401
    (dari HttpJwtAuth). Klaim is_staff sudah ikut di token JWT (map klaim
    default django-ninja-simple-jwt), jadi cek ini tidak perlu query DB
    dan berlaku untuk token yang sudah diterbitkan sebelum perbaikan."""

    def authenticate(self, request, token):
        result = super().authenticate(request, token)
        # super() sudah mengisi request.user (TokenUser stateless) atau
        # raise 401 bila token tak valid.
        if result is True and not getattr(request.user, "is_staff", False):
            raise HttpError(
                403, "Hanya staf (admin/dosen) yang boleh mengubah data.")
        return result


class CourseIn(Schema):
    name: str
    description: str = '-'
    price: int = 10000
    teacher_id: int
    max_students: int = 30


class CourseOut(Schema):
    id: int
    name: str
    description: Optional[str] = None
    price: int
    teacher_id: Optional[int] = None
    max_students: int


class MemberOut(Schema):
    id: int
    course_id: int
    user_id: int
    roles: str


@api.get("/courses", response=List[CourseOut])
def list_courses(request):
    return Course.objects.all()


# ---------- Pertemuan 10: Throttling, Pagination, Filtering, Sorting ----------
class CourseFilter(FilterSchema):
    search: Optional[str] = Field(None, q='name__icontains')
    price: Optional[int] = Field(None, q='price')


@api.get("/courses/browse", response=List[CourseOut],
         throttle=AnonRateThrottle("10/m"))
@paginate(PageNumberPagination, page_size=5)
def browse_courses(request, filters: CourseFilter = Query(...),
                   sort: str = "id"):
    qs = Course.objects.all()
    qs = filters.filter(qs)
    if sort in ("price", "-price", "name", "-name", "id", "-id"):
        qs = qs.order_by(sort)
    return qs


@api.get("/courses/{course_id}", response=CourseOut)
def get_course(request, course_id: int):
    return get_object_or_404(Course, id=course_id)


@api.post("/courses", response={201: CourseOut}, auth=StaffJwtAuth())
def create_course(request, payload: CourseIn):
    teacher = get_object_or_404(Dosen, id=payload.teacher_id)
    course = Course.objects.create(
        name=payload.name, description=payload.description,
        price=payload.price, teacher=teacher,
        max_students=payload.max_students)
    return 201, course


@api.put("/courses/{course_id}", response=CourseOut, auth=StaffJwtAuth())
def update_course(request, course_id: int, payload: CourseIn):
    course = get_object_or_404(Course, id=course_id)
    teacher = get_object_or_404(Dosen, id=payload.teacher_id)
    course.name = payload.name
    course.description = payload.description
    course.price = payload.price
    course.teacher = teacher
    course.max_students = payload.max_students
    course.save()
    return course


@api.delete("/courses/{course_id}", response={204: None}, auth=StaffJwtAuth())
def delete_course(request, course_id: int):
    course = get_object_or_404(Course, id=course_id)
    course.delete()
    return 204, None


@api.get("/members", response=List[MemberOut])
def list_members(request):
    return CourseMember.objects.all()


class MeOut(Schema):
    username: str
    email: str


@api.get("/users/me", response=MeOut, auth=HttpJwtAuth())
def me(request):
    # user hasil decode JWT tersedia di request.user
    return {"username": request.user.username,
            "email": request.user.email}
