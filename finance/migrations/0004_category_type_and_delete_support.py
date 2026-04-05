from django.db import migrations, models


def assign_category_types(apps, schema_editor):
    Category = apps.get_model("finance", "Category")
    FinancialRecord = apps.get_model("finance", "FinancialRecord")

    income_names = {
        "salary",
        "business income",
        "freelancing",
        "investments",
        "rental income",
        "bonus / incentives",
        "bonus",
        "other income",
        "consulting revenue",
        "product sales",
    }
    expense_names = {
        "food & dining",
        "transportation",
        "rent / housing",
        "utilities",
        "healthcare",
        "education",
        "shopping",
        "entertainment",
        "bills & subscriptions",
        "travel",
        "insurance",
        "emi / loans",
        "other expenses",
        "payroll",
        "cloud infrastructure",
        "marketing",
        "office operations",
    }

    for category in Category.objects.all():
        normalized = category.name.strip().lower()
        record = FinancialRecord.objects.filter(category=category).order_by("id").first()

        if normalized in income_names:
            category.category_type = "income"
        elif normalized in expense_names:
            category.category_type = "expense"
        elif record:
            category.category_type = record.record_type
        else:
            category.category_type = "expense"

        category.save(update_fields=["category_type"])


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0003_financialrecord_owner"),
    ]

    operations = [
        migrations.AlterField(
            model_name="category",
            name="name",
            field=models.CharField(max_length=80),
        ),
        migrations.AddField(
            model_name="category",
            name="category_type",
            field=models.CharField(
                choices=[("income", "Income"), ("expense", "Expense")],
                default="expense",
                max_length=20,
            ),
        ),
        migrations.RunPython(assign_category_types, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="category",
            constraint=models.UniqueConstraint(fields=("name", "category_type"), name="unique_category_name_per_type"),
        ),
    ]
