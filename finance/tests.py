from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, FinancialRecord, User


class FinanceAccessTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.income_category = Category.objects.create(name="Salary", category_type="income")
        self.expense_category = Category.objects.create(name="Food & Dining", category_type="expense")
        self.admin = User.objects.get(username="admina")
        self.admin.set_password("Admin@123")
        self.admin.save()
        self.analyst = User.objects.create_user(username="analyst", password="Analyst@123", role="analyst")
        self.viewer = User.objects.create_user(username="viewer", password="Viewer@123", role="viewer")
        FinancialRecord.objects.create(
            amount=Decimal("1200.00"),
            record_type="income",
            category=self.income_category,
            entry_date="2026-03-10",
            notes="Test revenue",
            owner=self.viewer,
            created_by=self.admin,
            updated_by=self.admin,
        )
        FinancialRecord.objects.create(
            amount=Decimal("800.00"),
            record_type="expense",
            category=self.expense_category,
            entry_date="2026-03-12",
            notes="Analyst expense",
            owner=self.analyst,
            created_by=self.admin,
            updated_by=self.admin,
        )
        FinancialRecord.objects.create(
            amount=Decimal("5000.00"),
            record_type="income",
            category=self.income_category,
            entry_date="2026-03-14",
            notes="Legacy admin data",
            owner=self.admin,
            created_by=self.admin,
            updated_by=self.admin,
        )

    def test_analyst_can_access_dashboard(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("analyst-dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_viewer_can_access_dashboard(self):
        self.client.login(username="viewer", password="Viewer@123")
        response = self.client.get(reverse("viewer-dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_admin_can_access_dashboard(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.get(reverse("admin-dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_viewer_can_access_records_read_only(self):
        self.client.login(username="viewer", password="Viewer@123")
        response = self.client.get(reverse("record-list"))
        self.assertEqual(response.status_code, 200)

    def test_viewer_cannot_create_record(self):
        self.client.login(username="viewer", password="Viewer@123")
        response = self.client.get(reverse("record-create"))
        self.assertEqual(response.status_code, 302)

    def test_analyst_can_access_records(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-list"))
        self.assertEqual(response.status_code, 200)

    def test_analyst_cannot_access_user_management(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("user-list"))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_access_category_management(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.get(reverse("category-list"))
        self.assertEqual(response.status_code, 200)

    def test_analyst_cannot_access_category_management(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("category-list"))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_create_category(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(
            reverse("category-create"),
            {
                "name": "Travel",
                "category_type": "expense",
                "description": "Travel and field visit expenses",
                "is_active": True,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Category.objects.filter(name="Travel", category_type="expense", is_active=True).exists())

    def test_admin_can_delete_unused_category(self):
        extra_category = Category.objects.create(name="Freelancing", category_type="income")
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(reverse("category-delete", args=[extra_category.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Category.objects.filter(pk=extra_category.pk).exists())

    def test_admin_cannot_delete_used_category(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(reverse("category-delete", args=[self.income_category.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Category.objects.filter(pk=self.income_category.pk).exists())

    def test_admin_can_create_record(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(
            reverse("record-create"),
            {
                "owner": self.viewer.id,
                "amount": "999.00",
                "record_type": "expense",
                "category": self.expense_category.id,
                "entry_date": "2026-03-11",
                "notes": "Office supply order",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(FinancialRecord.objects.active().count(), 4)

    def test_record_create_rejects_wrong_category_type(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(
            reverse("record-create"),
            {
                "owner": self.viewer.id,
                "amount": "999.00",
                "record_type": "expense",
                "category": self.income_category.id,
                "entry_date": "2026-03-11",
                "notes": "Wrong category type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a category that matches the record type.")

    def test_dashboard_api_returns_totals(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("dashboard-summary-api"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_income"], "1200")

    def test_admin_dashboard_api_excludes_admin_owned_records(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.get(reverse("dashboard-summary-api"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_income"], "1200")
        self.assertEqual(response.json()["total_expense"], "800")

    def test_viewer_only_sees_owned_records(self):
        self.client.login(username="viewer", password="Viewer@123")
        response = self.client.get(reverse("record-list"))
        self.assertContains(response, "Test revenue")
        self.assertNotContains(response, "Analyst expense")

    def test_viewer_api_is_scoped_to_owned_records(self):
        self.client.login(username="viewer", password="Viewer@123")
        response = self.client.get(reverse("dashboard-summary-api"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["error"]["message"], "Permission denied.")

    def test_records_api_supports_type_and_month_filter(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"type": "income", "date": "2026-03"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["limit"], 10)
        self.assertTrue(all(item["type"] == "income" for item in payload["results"]))

    def test_records_api_supports_category_name_filter(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"category": "Food & Dining"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["category"], "Food & Dining")

    def test_records_api_rejects_invalid_month_filter(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"date": "2026-13"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"]["message"], "Invalid date filter. Use YYYY-MM for the date parameter."
        )

    def test_records_api_supports_pagination(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"page": 2, "limit": 1, "sort": "-date"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 3)
        self.assertEqual(payload["page"], 2)
        self.assertEqual(payload["limit"], 1)
        self.assertEqual(payload["total_pages"], 3)
        self.assertEqual(len(payload["results"]), 1)
        self.assertEqual(payload["results"][0]["description"], "Analyst expense")

    def test_records_api_rejects_invalid_pagination_values(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"page": 0, "limit": "abc"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_pagination")

    def test_records_api_supports_sort_and_search(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"search": "food", "sort": "-amount"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["category"], "Food & Dining")

    def test_records_api_rejects_invalid_sort(self):
        self.client.login(username="analyst", password="Analyst@123")
        response = self.client.get(reverse("record-api"), {"sort": "notes"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "invalid_query_parameter")

    def test_record_create_rejects_future_date(self):
        self.client.login(username="admina", password="Admin@123")
        response = self.client.post(
            reverse("record-create"),
            {
                "owner": self.viewer.id,
                "amount": "999.00",
                "record_type": "expense",
                "category": self.expense_category.id,
                "entry_date": "2099-03-11",
                "notes": "Future expense",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Entry date cannot be in the future.")

    def test_viewer_signup_creates_viewer_user(self):
        response = self.client.post(
            reverse("viewer-signup"),
            {
                "username": "newviewer",
                "first_name": "New",
                "last_name": "User",
                "email": "new@example.com",
                "job_title": "Observer",
                "password1": "StrongPass@123",
                "password2": "StrongPass@123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="newviewer", role="viewer").exists())

    def test_analyst_signup_creates_analyst_user(self):
        response = self.client.post(
            reverse("analyst-signup"),
            {
                "username": "newanalyst",
                "first_name": "Ana",
                "last_name": "Lyst",
                "email": "analyst@example.com",
                "job_title": "Analyst",
                "password1": "StrongPass@123",
                "password2": "StrongPass@123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="newanalyst", role="analyst").exists())

    def test_viewer_portal_rejects_analyst_user(self):
        response = self.client.post(
            reverse("viewer-login"),
            {"username": "analyst", "password": "Analyst@123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "wrong portal")

    def test_admin_login_redirects_to_admin_dashboard(self):
        response = self.client.post(
            reverse("admin-login"),
            {"username": "admina", "password": "Admin@123"},
        )
        self.assertRedirects(response, reverse("admin-dashboard"))
