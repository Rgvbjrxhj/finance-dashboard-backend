from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Roles(models.TextChoices):
        VIEWER = "viewer", "Viewer"
        ANALYST = "analyst", "Analyst"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=10, choices=Roles.choices, default=Roles.VIEWER)
    job_title = models.CharField(max_length=120, blank=True)

    @property
    def is_admin_role(self):
        return self.role == self.Roles.ADMIN

    def save(self, *args, **kwargs):
        if self.role == self.Roles.ADMIN:
            self.is_staff = True
        elif not self.is_superuser:
            self.is_staff = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class Category(models.Model):
    class CategoryType(models.TextChoices):
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    name = models.CharField(max_length=80)
    category_type = models.CharField(max_length=20, choices=CategoryType.choices, default=CategoryType.EXPENSE)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            models.UniqueConstraint(fields=["name", "category_type"], name="unique_category_name_per_type"),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_category_type_display()})"


class FinancialRecordQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)


class FinancialRecord(models.Model):
    class RecordType(models.TextChoices):
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    record_type = models.CharField(max_length=20, choices=RecordType.choices)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="records")
    entry_date = models.DateField()
    notes = models.TextField(blank=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="financial_records",
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_financial_records",
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_financial_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = FinancialRecordQuerySet.as_manager()

    class Meta:
        ordering = ["-entry_date", "-created_at"]

    def clean(self):
        super().clean()
        if self.category_id and self.record_type and self.category.category_type != self.record_type:
            raise ValidationError({"category": "Category type must match the selected record type."})

    def soft_delete(self, user=None):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        if user:
            self.updated_by = user
        self.save(update_fields=["is_deleted", "deleted_at", "updated_by", "updated_at"])

    def __str__(self):
        owner_name = self.owner.get_full_name() or self.owner.username if self.owner else "Unassigned"
        return f"{owner_name} - {self.get_record_type_display()} - {self.category.name} - {self.amount}"
