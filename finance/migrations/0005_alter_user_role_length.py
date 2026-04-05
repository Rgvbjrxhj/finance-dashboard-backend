from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0004_category_type_and_delete_support"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[("viewer", "Viewer"), ("analyst", "Analyst"), ("admin", "Admin")],
                default="viewer",
                max_length=10,
            ),
        ),
    ]
