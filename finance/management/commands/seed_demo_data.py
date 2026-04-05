from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from finance.models import Category, FinancialRecord, User


class Command(BaseCommand):
    help = "Seed demo users and categories. Sample financial records are optional."

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-sample-records",
            action="store_true",
            help="Create demo financial records assigned to the demo viewer account.",
        )

    def handle(self, *args, **options):
        admin_user, _ = User.objects.get_or_create(
            username="admina",
            defaults={
                "first_name": "Ava",
                "last_name": "Sharma",
                "email": "admina@finance.local",
                "role": User.Roles.ADMIN,
                "job_title": "Finance Director",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.role = User.Roles.ADMIN
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password("Admin@123")
        admin_user.save()

        analyst_user, _ = User.objects.get_or_create(
            username="analyst",
            defaults={
                "first_name": "Rohan",
                "last_name": "Patil",
                "email": "analyst@northstar.local",
                "role": User.Roles.ANALYST,
                "job_title": "Financial Analyst",
            },
        )
        analyst_user.role = User.Roles.ANALYST
        analyst_user.set_password("Analyst@123")
        analyst_user.save()

        viewer_user, _ = User.objects.get_or_create(
            username="viewer",
            defaults={
                "first_name": "Mia",
                "last_name": "Kapoor",
                "email": "viewer@northstar.local",
                "role": User.Roles.VIEWER,
                "job_title": "Board Viewer",
            },
        )
        viewer_user.role = User.Roles.VIEWER
        viewer_user.set_password("Viewer@123")
        viewer_user.save()

        category_rows = [
            ("Salary", "income", "Monthly or fixed earnings from employment"),
            ("Business Income", "income", "Profit earned from business operations"),
            ("Freelancing", "income", "Payments from freelance or contract work"),
            ("Investments", "income", "Dividends, interest, and capital gains"),
            ("Rental Income", "income", "Income earned from property rentals"),
            ("Bonus / Incentives", "income", "Extra earnings beyond regular salary"),
            ("Other Income", "income", "Any other income not covered by standard categories"),
            ("Food & Dining", "expense", "Meals, groceries, and restaurant spending"),
            ("Transportation", "expense", "Fuel, fares, and travel within the city"),
            ("Rent / Housing", "expense", "Rent, maintenance, and housing costs"),
            ("Utilities", "expense", "Electricity, water, internet, and utility bills"),
            ("Healthcare", "expense", "Medical bills, medicines, and treatment costs"),
            ("Education", "expense", "Tuition, courses, books, and learning expenses"),
            ("Shopping", "expense", "Clothing, personal items, and general purchases"),
            ("Entertainment", "expense", "Movies, outings, hobbies, and fun spending"),
            ("Bills & Subscriptions", "expense", "Recurring bills and subscription payments"),
            ("Travel", "expense", "Trips, hotel bookings, and travel tickets"),
            ("Insurance", "expense", "Health, life, vehicle, or other insurance premiums"),
            ("EMI / Loans", "expense", "Loan repayments and EMI obligations"),
            ("Other Expenses", "expense", "Any other expense not covered by standard categories"),
        ]
        categories = {}
        for name, category_type, description in category_rows:
            categories[name], created = Category.objects.get_or_create(
                name=name,
                category_type=category_type,
                defaults={"description": description},
            )
            if not categories[name].description:
                categories[name].description = description
                categories[name].save(update_fields=["description"])

        if not options["with_sample_records"]:
            self.stdout.write(
                self.style.SUCCESS("Demo users and categories created. No sample financial records were added.")
            )
            return

        FinancialRecord.objects.filter(notes__in={
            "Quarterly enterprise consulting",
            "Annual license renewals",
            "Monthly payroll cycle",
            "Managed hosting and storage",
            "Regional campaign launch",
            "Facilities and operations",
        }).delete()
        start = date.today().replace(day=1) - timedelta(days=180)
        demo_rows = [
            (Decimal("250000.00"), "income", "Business Income", 10, "Quarterly enterprise consulting"),
            (Decimal("180000.00"), "income", "Freelancing", 20, "Annual license renewals"),
            (Decimal("95000.00"), "expense", "Rent / Housing", 25, "Monthly payroll cycle"),
            (Decimal("30000.00"), "expense", "Utilities", 28, "Managed hosting and storage"),
            (Decimal("22000.00"), "expense", "Travel", 35, "Regional campaign launch"),
            (Decimal("15000.00"), "expense", "Bills & Subscriptions", 45, "Facilities and operations"),
        ]

        for month_offset in range(6):
            base_date = start + timedelta(days=month_offset * 30)
            for amount, record_type, category_name, day_offset, notes in demo_rows:
                FinancialRecord.objects.create(
                    amount=amount + Decimal(str(month_offset * 2500)),
                    record_type=record_type,
                    category=categories[category_name],
                    entry_date=base_date + timedelta(days=day_offset),
                    notes=notes,
                    owner=viewer_user,
                    created_by=admin_user,
                    updated_by=admin_user,
                )

        self.stdout.write(self.style.SUCCESS("Demo finance data created successfully for the viewer account."))
