import os

import django
from django.core.management import call_command

django.setup()
call_command("migrate", interactive=False)

from accounts.models import User
from organizations.models import Organization

# The upstream bootstrap resets an existing user's password. Run it only on a fresh DB.
if not Organization.objects.exists() and not User.objects.exists():
    call_command(
        "create_initial_organization",
        name="Umbrel Academy", slug="umbrel-academy", admin_email="admin@tutorloom.local",
        password=os.environ["INITIAL_ADMIN_PASSWORD"], first_name="Institute", last_name="Admin",
    )
