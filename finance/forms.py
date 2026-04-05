from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import Category, FinancialRecord, User


class CategorySelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        if value:
            try:
                category_value = getattr(value, "value", value)
                category = self.choices.queryset.get(pk=category_value)
                option["attrs"]["data-category-type"] = category.category_type
            except Category.DoesNotExist:
                pass
        return option


class FinanceAuthenticationForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={"placeholder": "Username"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Password"}))


class UserCreateForm(UserCreationForm):
    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "job_title",
            "role",
            "is_active",
        )


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "job_title")

    def save(self, commit=True, role=User.Roles.VIEWER):
        user = super().save(commit=False)
        user.role = role
        user.is_active = True
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "email",
            "job_title",
            "role",
            "is_active",
        )


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "category_type", "description", "is_active")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional details about this category"}),
        }


class FinancialRecordForm(forms.ModelForm):
    entry_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    class Meta:
        model = FinancialRecord
        fields = ("owner", "amount", "record_type", "category", "entry_date", "notes")
        widgets = {
            "category": CategorySelect(),
            "notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Optional context for auditors or analysts"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True).order_by("category_type", "name")
        self.fields["owner"].queryset = User.objects.filter(is_active=True).exclude(role=User.Roles.ADMIN).order_by(
            "username"
        )
        self.fields["owner"].required = True
        self.fields["owner"].help_text = "Select the user this income or expense belongs to."

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        record_type = cleaned_data.get("record_type")
        amount = cleaned_data.get("amount")
        owner = cleaned_data.get("owner")
        entry_date = cleaned_data.get("entry_date")
        if category and record_type and category.category_type != record_type:
            self.add_error("category", "Choose a category that matches the record type.")
        if amount is not None and amount <= 0:
            self.add_error("amount", "Amount must be positive.")
        if owner and not owner.is_active:
            self.add_error("owner", "Choose an active user.")
        if entry_date and entry_date > timezone.localdate():
            self.add_error("entry_date", "Entry date cannot be in the future.")
        return cleaned_data
