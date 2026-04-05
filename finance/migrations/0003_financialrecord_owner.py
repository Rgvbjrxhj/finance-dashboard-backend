from django.conf import settings
from django.db import migrations, models


def assign_existing_record_owners(apps, schema_editor):
    User = apps.get_model("finance", "User")
    FinancialRecord = apps.get_model("finance", "FinancialRecord")

    fallback_owner = (
        User.objects.filter(role="admin", is_active=True).order_by("id").first()
        or User.objects.filter(is_active=True).order_by("id").first()
    )

    for record in FinancialRecord.objects.filter(owner__isnull=True):
        owner = record.created_by or record.updated_by or fallback_owner
        if owner:
            record.owner = owner
            record.save(update_fields=["owner"])


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0002_default_admina"),
    ]

    operations = [
        migrations.AddField(
            model_name="financialrecord",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=models.deletion.CASCADE,
                related_name="financial_records",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(assign_existing_record_owners, migrations.RunPython.noop),
    ]
