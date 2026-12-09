"""Delete the legacy default 'admin' user on every boot and optionally
create a superuser from environment variables.

- Any user named 'admin' is deleted (the old seed used admin/admin).
- If DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_EMAIL and
  DJANGO_SUPERUSER_PASSWORD are all set, a superuser with those
  credentials is created (or its password updated). Nothing is created
  when the vars are absent, and no password is ever hardcoded here.
"""
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Remove legacy 'admin' user; optionally create superuser from env."

    def handle(self, *args, **options):
        User = get_user_model()
        deleted, _ = User.objects.filter(username="admin").delete()
        if deleted:
            self.stdout.write(f"Removed legacy user 'admin' ({deleted} row(s)).")
        else:
            self.stdout.write("No legacy user 'admin' found.")

        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not (username and email and password):
            self.stdout.write("No superuser env vars set; skipping superuser creation.")
            return
        try:
            validate_password(password)
        except ValidationError as e:
            self.stdout.write(self.style.WARNING(
                "DJANGO_SUPERUSER_PASSWORD failed validation (%s); "
                "superuser NOT created." % "; ".join(e.messages)))
            return
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "is_staff": True, "is_superuser": True},
        )
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()
        self.stdout.write(
            f"Superuser '{username}' {'created' if created else 'updated'}."
        )
