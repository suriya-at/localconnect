"""Create or update a deployment-gated Django administrator.

Credentials are intentionally read only from the process environment. This
command is not exposed through an HTTP endpoint or registered in any URLconf.
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create or update the deployment-gated Django administrator."

    def handle(self, *args, **options):
        if os.environ.get("BOOTSTRAP_ADMIN_ON_DEPLOY", "").lower() != "true":
            raise CommandError("Administrator provisioning is disabled.")

        username = os.environ.get("DJANGO_ADMIN_USERNAME", "").strip()
        password = os.environ.get("DJANGO_ADMIN_PASSWORD", "")

        if not username or not password:
            raise CommandError("Required administrator environment variables are missing.")

        user_model = get_user_model()
        username_field = user_model.USERNAME_FIELD
        lookup = {username_field: username}

        # Validate before creating or updating anything. The password itself is
        # never included in command output, an exception message, or a log.
        candidate = user_model(**lookup)
        try:
            validate_password(password, candidate)
        except Exception as exc:
            raise CommandError(
                "The administrator password does not meet Django's password policy."
            ) from exc

        with transaction.atomic():
            user, created = user_model._default_manager.get_or_create(**lookup)
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.set_password(password)
            if created:
                user.save()
            else:
                user.save(update_fields=["is_staff", "is_superuser", "is_active", "password"])

        action = "created" if created else "updated"
        self.stdout.write(self.style.SUCCESS(f"Administrator '{username}' {action} successfully."))
