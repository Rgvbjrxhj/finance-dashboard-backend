from django.contrib.auth.hashers import make_password
from django.db import migrations


def create_default_admina(apps, schema_editor):
    User = apps.get_model("finance", "User")
    user, created = User.objects.get_or_create(
        username="admina",
        defaults={
            "email": "admina@finance.local",
            "first_name": "Ava",
            "last_name": "Sharma",
            "role": "admin",
            "job_title": "Finance Director",
            "is_staff": True,
            "is_superuser": True,
            "is_active": True,
            "password": make_password("Admin@123"),
        },
    )
    if not created:
        user.email = "admina@finance.local"
        user.first_name = user.first_name or "Ava"
        user.last_name = user.last_name or "Sharma"
        user.role = "admin"
        user.job_title = user.job_title or "Finance Director"
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        if not user.password:
            user.password = make_password("Admin@123")
        user.save()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_default_admina, noop),
    ]
