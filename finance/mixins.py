from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import JsonResponse
from django.shortcuts import redirect


def redirect_to_role_dashboard(user):
    dashboard_name = {
        "viewer": "viewer-dashboard",
        "analyst": "analyst-dashboard",
        "admin": "admin-dashboard",
    }.get(getattr(user, "role", "viewer"), "viewer-dashboard")
    return redirect(dashboard_name)


class ActiveUserRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_active

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Please log in to continue.")
            return redirect("login")
        messages.error(self.request, "You do not have permission to access that page.")
        return redirect_to_role_dashboard(self.request.user)


class RecordReadRequiredMixin(ActiveUserRequiredMixin):
    def test_func(self):
        return super().test_func() and self.request.user.role in {"viewer", "analyst", "admin"}


class AnalystRequiredMixin(ActiveUserRequiredMixin):
    def test_func(self):
        user = self.request.user
        return super().test_func() and user.role in {"analyst", "admin"}


class AdminRequiredMixin(ActiveUserRequiredMixin):
    def test_func(self):
        user = self.request.user
        return super().test_func() and user.role == "admin"


class SummaryAccessRequiredMixin(ActiveUserRequiredMixin):
    def test_func(self):
        user = self.request.user
        return super().test_func() and user.role in {"analyst", "admin"}


class ApiAccessMixin(UserPassesTestMixin):
    allowed_roles = set()

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_active and user.role in self.allowed_roles

    def handle_no_permission(self):
        user = self.request.user
        if not user.is_authenticated:
            return JsonResponse(
                {"error": {"code": "authentication_required", "message": "Authentication required."}},
                status=401,
            )
        if not user.is_active:
            return JsonResponse(
                {"error": {"code": "inactive_user", "message": "Inactive users cannot access this resource."}},
                status=403,
            )
        return JsonResponse({"error": {"code": "permission_denied", "message": "Permission denied."}}, status=403)
