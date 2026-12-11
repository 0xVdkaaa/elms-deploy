"""Create/update the three demo accounts from password HASHES in env vars.

Runs on every boot (after `ensure_admin` in entrypoint.sh) so the demo
accounts survive the ephemeral SQLite database on Render.

Env vars (values are full Django password hashes, e.g. pbkdf2_sha256$...):
- DEMO_ADMIN_PASSWORD_HASH    -> user 'admin'     (staff + superuser)
- DEMO_AJIB_PASSWORD_HASH     -> user 'ajib'      (staff, dosen)
- DEMO_RIZQYADP_PASSWORD_HASH -> user 'rizqyadp'  (mahasiswa, plain user)

Group assignment (fix 11 Des 2026 — tombol "Gabung Kelas Ini" di
course_detail hanya muncul bila user masuk grup "Mahasiswa", dan
dashboard dosen hanya terisi bila user masuk grup "Dosen"; sebelumnya
tidak ada demo user yang masuk grup mana pun, jadi rizqyadp tidak
pernah melihat tombol daftar):
- 'ajib'     -> grup "Dosen"
- 'rizqyadp' -> grup "Mahasiswa"
- 'admin'    -> tanpa grup (superuser dialihkan ke /admin/ dari home)

Rules:
- No password (plain or hashed) is ever hardcoded here or logged.
- A missing/invalid env var only skips that user; the app still boots.
- The hash is assigned directly to user.password (already hashed — never
  run through set_password, which would double-hash it).
- Flags are only ever ADDED, never removed — except for 'rizqyadp',
  whose flags are FORCED to plain on every boot (is_staff=False,
  is_superuser=False). Reason: `ensure_admin` runs first in
  entrypoint.sh and creates a superuser with username 'rizqyadp'
  (from DJANGO_SUPERUSER_*); without forcing, that account would
  stay a superuser with the demo password and its JWT would carry
  is_staff=True, defeating the StaffJwtAuth role check. The
  superuser login for /admin/ is the demo account 'admin', NOT
  'rizqyadp'. 'ajib' only gains is_staff.
"""
import os
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

HASH_RE = re.compile(r"^pbkdf2_sha256\$\d+\$[^$]+\$[^$]+$")

# username -> (env var, email, is_staff, is_superuser, group)
# is_staff/is_superuser of None means "leave as-is".
# group of None means "no group".
DEMO_USERS = {
    "admin": ("DEMO_ADMIN_PASSWORD_HASH", "admin@elms.0xvdkaaa.com", True, True, None),
    "ajib": ("DEMO_AJIB_PASSWORD_HASH", "ajib.susanto@dsn.dinus.ac.id", True, None, "Dosen"),
    "rizqyadp": ("DEMO_RIZQYADP_PASSWORD_HASH", "111202013139@mhs.dinus.ac.id", False, False, "Mahasiswa"),
}


class Command(BaseCommand):
    help = "Create/update demo accounts from password hashes in env vars."

    def handle(self, *args, **options):
        User = get_user_model()
        for username, (env_var, email, is_staff, is_superuser, group_name) in DEMO_USERS.items():
            password_hash = os.environ.get(env_var, "").strip()
            if not password_hash:
                self.stdout.write(f"No {env_var} set; skipping demo user '{username}'.")
                continue
            if not HASH_RE.match(password_hash):
                self.stdout.write(self.style.WARNING(
                    f"{env_var} is not a valid pbkdf2_sha256 hash; "
                    f"demo user '{username}' NOT created/updated."))
                continue
            user, created = User.objects.get_or_create(
                username=username, defaults={"email": email, "is_active": True})
            user.email = email
            user.is_active = True
            if is_staff is not None:
                user.is_staff = is_staff
            if is_superuser is not None:
                user.is_superuser = is_superuser
            user.password = password_hash
            user.save()
            if group_name:
                group, _ = Group.objects.get_or_create(name=group_name)
                user.groups.add(group)
            self.stdout.write(
                f"Demo user '{username}' {'created' if created else 'updated'}"
                + (f" (grup {group_name})" if group_name else ".")
            )
