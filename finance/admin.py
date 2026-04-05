from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Category, FinancialRecord, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active", "is_staff")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Finance Access", {"fields": ("role", "job_title")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Finance Access", {"fields": ("role", "job_title")}),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    search_fields = ("name",)
    list_filter = ("is_active",)


@admin.register(FinancialRecord)
class FinancialRecordAdmin(admin.ModelAdmin):
    list_display = ("entry_date", "record_type", "category", "amount", "created_by", "is_deleted")
    list_filter = ("record_type", "category", "is_deleted", "entry_date")
    search_fields = ("notes", "category__name")
    autocomplete_fields = ("category", "created_by", "updated_by")
