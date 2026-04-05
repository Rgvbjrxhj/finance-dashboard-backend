from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.core.paginator import EmptyPage, Paginator
from django.db.models import Count
from django.db.models import Q
from django.db.models import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from .forms import CategoryForm, FinanceAuthenticationForm, FinancialRecordForm, SignUpForm, UserCreateForm, UserUpdateForm
from .mixins import (
    ActiveUserRequiredMixin,
    AdminRequiredMixin,
    AnalystRequiredMixin,
    ApiAccessMixin,
    RecordReadRequiredMixin,
    SummaryAccessRequiredMixin,
)
from .models import Category, FinancialRecord, User
from .serializers import serialize_dashboard_summary, serialize_record
from .services import RECORD_SORT_FIELDS, build_dashboard_summary, get_filtered_records, get_record_queryset


ROLE_PORTAL_COPY = {
    "viewer": {
        "label": "Viewer",
        "title": "Viewer access",
        "subtitle": "Read-only finance dashboards and record visibility",
        "description": "Use this portal if you only need to monitor summaries and inspect records without making changes.",
        "signup_message": "Need a viewer account?",
    },
    "analyst": {
        "label": "Analyst",
        "title": "Analyst access",
        "subtitle": "Finance analysis, filtering, and reporting",
        "description": "Use this portal if you review records, compare trends, and prepare finance insights.",
        "signup_message": "Need an analyst account?",
    },
    "admin": {
        "label": "Admin",
        "title": "Admin access",
        "subtitle": "Operational control and access management",
        "description": "Use this portal for full finance record control, user management, and access governance.",
        "signup_message": "",
    },
}


def get_query_string_without_page(request):
    query_params = request.GET.copy()
    query_params.pop("page", None)
    return query_params.urlencode()


def api_error_response(message, *, status, code, details=None):
    payload = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if details:
        payload["error"]["details"] = details
    return JsonResponse(payload, status=status)


def get_dashboard_url_for_role(role):
    role_dashboard_map = {
        User.Roles.VIEWER: "viewer-dashboard",
        User.Roles.ANALYST: "analyst-dashboard",
        User.Roles.ADMIN: "admin-dashboard",
    }
    return reverse(role_dashboard_map.get(role, "viewer-dashboard"))


class PortalHomeView(TemplateView):
    template_name = "registration/portal_home.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_active:
            return redirect(get_dashboard_url_for_role(request.user.role))
        return super().dispatch(request, *args, **kwargs)


class RoleLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = FinanceAuthenticationForm
    redirect_authenticated_user = False
    portal_role = None

    def get_success_url(self):
        user = self.request.user
        if user.is_authenticated and user.is_active:
            return get_dashboard_url_for_role(user.role)
        return super().get_success_url()

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_active:
            return redirect(get_dashboard_url_for_role(request.user.role))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["portal"] = ROLE_PORTAL_COPY[self.portal_role]
        context["portal_role"] = self.portal_role
        return context

    def form_valid(self, form):
        user = form.get_user()
        if user.role != self.portal_role:
            form.add_error(None, f"This account does not belong to the {self.portal_role} portal.")
            return self.form_invalid(form)
        return super().form_valid(form)


class ViewerLoginView(RoleLoginView):
    portal_role = User.Roles.VIEWER


class AnalystLoginView(RoleLoginView):
    portal_role = User.Roles.ANALYST


class AdminLoginView(RoleLoginView):
    portal_role = User.Roles.ADMIN


class RoleSignUpView(CreateView):
    form_class = SignUpForm
    template_name = "registration/signup.html"
    portal_role = None

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(get_dashboard_url_for_role(request.user.role))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["portal"] = ROLE_PORTAL_COPY[self.portal_role]
        context["portal_role"] = self.portal_role
        return context

    def get_success_url(self):
        return get_dashboard_url_for_role(self.portal_role)

    def form_valid(self, form):
        self.object = form.save(role=self.portal_role)
        login(self.request, self.object)
        messages.success(self.request, "Your account has been created successfully.")
        return redirect(self.get_success_url())


class ViewerSignUpView(RoleSignUpView):
    portal_role = User.Roles.VIEWER


class AnalystSignUpView(RoleSignUpView):
    portal_role = User.Roles.ANALYST


class DashboardContextMixin:
    def build_dashboard_context(self):
        user = self.request.user
        summary = build_dashboard_summary(user=user, dashboard_scope=True)
        scoped_records = get_record_queryset(user=user, dashboard_scope=True)
        return {
            "summary": summary,
            "recent_records": scoped_records[:8],
            "category_count": Category.objects.filter(is_active=True).count(),
            "active_user_count": User.objects.filter(is_active=True).count(),
            "monthly_trend_points": len(summary["monthly_trends"]),
            "recent_activity_count": len(summary["recent_activity"]),
            "can_view_records": user.role in {"viewer", "analyst", "admin"},
            "can_manage_records": user.role == "admin",
            "can_manage_users": user.role == "admin",
        }


class ViewerDashboardView(LoginRequiredMixin, RecordReadRequiredMixin, DashboardContextMixin, TemplateView):
    template_name = "finance/viewer_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.build_dashboard_context())
        context["dashboard_title"] = "Viewer dashboard"
        return context


class AnalystDashboardView(LoginRequiredMixin, AnalystRequiredMixin, DashboardContextMixin, TemplateView):
    template_name = "finance/analyst_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.build_dashboard_context())
        context["dashboard_title"] = "Analyst dashboard"
        return context


class AdminDashboardView(LoginRequiredMixin, AdminRequiredMixin, DashboardContextMixin, TemplateView):
    template_name = "finance/admin_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.build_dashboard_context())
        context["dashboard_title"] = "Admin dashboard"
        return context


class FinancialRecordListView(LoginRequiredMixin, RecordReadRequiredMixin, ListView):
    template_name = "finance/record_list.html"
    model = FinancialRecord
    context_object_name = "records"
    paginate_by = 10

    def get_queryset(self):
        try:
            return get_filtered_records(self.request.GET, user=self.request.user)
        except ValueError as exc:
            messages.warning(self.request, str(exc))
            return get_record_queryset(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(is_active=True)
        context["filters"] = self.request.GET
        context["query_string"] = get_query_string_without_page(self.request)
        context["can_manage_records"] = self.request.user.role == "admin"
        context["is_analysis_role"] = self.request.user.role in {"analyst", "admin"}
        context["sort_options"] = [
            ("date", "Date: oldest first"),
            ("-date", "Date: newest first"),
            ("amount", "Amount: low to high"),
            ("-amount", "Amount: high to low"),
            ("category", "Category: A-Z"),
            ("-category", "Category: Z-A"),
            ("owner", "Owner: A-Z"),
            ("-owner", "Owner: Z-A"),
        ]
        return context


class FinancialRecordCreateView(LoginRequiredMixin, AdminRequiredMixin, CreateView):
    model = FinancialRecord
    form_class = FinancialRecordForm
    template_name = "finance/record_form.html"
    success_url = reverse_lazy("record-list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        messages.success(self.request, "Financial record created successfully.")
        return super().form_valid(form)


class FinancialRecordUpdateView(LoginRequiredMixin, AdminRequiredMixin, UpdateView):
    model = FinancialRecord
    form_class = FinancialRecordForm
    template_name = "finance/record_form.html"
    success_url = reverse_lazy("record-list")

    def get_queryset(self):
        return FinancialRecord.objects.active()

    def form_valid(self, form):
        form.instance.updated_by = self.request.user
        messages.success(self.request, "Financial record updated successfully.")
        return super().form_valid(form)


class FinancialRecordDeleteView(LoginRequiredMixin, AdminRequiredMixin, DeleteView):
    model = FinancialRecord
    template_name = "finance/record_confirm_delete.html"
    success_url = reverse_lazy("record-list")

    def get_queryset(self):
        return FinancialRecord.objects.active()

    def form_valid(self, form):
        self.object.soft_delete(user=self.request.user)
        messages.success(self.request, "Financial record archived successfully.")
        return redirect(self.success_url)


class UserListView(LoginRequiredMixin, AdminRequiredMixin, ListView):
    template_name = "finance/user_list.html"
    model = User
    context_object_name = "users"
    paginate_by = 10

    def get_queryset(self):
        queryset = User.objects.order_by("username")
        status = self.request.GET.get("status")
        role = self.request.GET.get("role")
        search = self.request.GET.get("search")
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        if role:
            queryset = queryset.filter(role=role)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(job_title__icontains=search)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["roles"] = User.Roles
        context["filters"] = self.request.GET
        context["query_string"] = get_query_string_without_page(self.request)
        return context


class UserCreateView(LoginRequiredMixin, AdminRequiredMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = "finance/user_form.html"
    success_url = reverse_lazy("user-list")

    def form_valid(self, form):
        messages.success(self.request, "User created successfully.")
        return super().form_valid(form)


class UserUpdateView(LoginRequiredMixin, AdminRequiredMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    template_name = "finance/user_form.html"
    success_url = reverse_lazy("user-list")

    def form_valid(self, form):
        messages.success(self.request, "User updated successfully.")
        return super().form_valid(form)


class ToggleUserStatusView(LoginRequiredMixin, AdminRequiredMixin, View):
    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            messages.warning(request, "You cannot deactivate your own account.")
            return redirect("user-list")

        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        state = "activated" if user.is_active else "deactivated"
        messages.success(request, f"User {user.username} has been {state}.")
        return redirect("user-list")


class CategoryListView(LoginRequiredMixin, AdminRequiredMixin, ListView):
    template_name = "finance/category_list.html"
    model = Category
    context_object_name = "categories"
    paginate_by = 10

    def get_queryset(self):
        queryset = Category.objects.annotate(usage_count=Count("records")).order_by("category_type", "name")
        status = self.request.GET.get("status")
        category_type = self.request.GET.get("category_type")
        search = self.request.GET.get("search")
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        if category_type:
            queryset = queryset.filter(category_type=category_type)
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(description__icontains=search))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = self.request.GET
        context["query_string"] = get_query_string_without_page(self.request)
        context["category_types"] = Category.CategoryType
        return context


class CategoryCreateView(LoginRequiredMixin, AdminRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "finance/category_form.html"
    success_url = reverse_lazy("category-list")

    def form_valid(self, form):
        messages.success(self.request, "Category created successfully.")
        return super().form_valid(form)


class CategoryUpdateView(LoginRequiredMixin, AdminRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "finance/category_form.html"
    success_url = reverse_lazy("category-list")

    def form_valid(self, form):
        messages.success(self.request, "Category updated successfully.")
        return super().form_valid(form)


class ToggleCategoryStatusView(LoginRequiredMixin, AdminRequiredMixin, View):
    def get(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        category.is_active = not category.is_active
        category.save(update_fields=["is_active"])
        state = "activated" if category.is_active else "deactivated"
        messages.success(request, f"Category {category.name} has been {state}.")
        return redirect("category-list")


class CategoryDeleteView(LoginRequiredMixin, AdminRequiredMixin, View):
    def post(self, request, pk):
        category = get_object_or_404(Category, pk=pk)
        category_name = category.name
        try:
            category.delete()
            messages.success(request, f"Category {category_name} deleted successfully.")
        except ProtectedError:
            messages.warning(
                request,
                f"Category {category_name} is already used in financial records and cannot be deleted.",
            )
        return redirect("category-list")


class FinancialRecordApiView(ApiAccessMixin, View):
    allowed_roles = {"viewer", "analyst", "admin"}

    def get(self, request, *args, **kwargs):
        try:
            records = get_filtered_records(request.GET, user=request.user)
        except ValueError as exc:
            error_message = str(exc)
            if "month must be" in error_message or "Invalid isoformat string" in error_message:
                error_message = "Invalid date filter. Use YYYY-MM for the date parameter."
            return api_error_response(error_message, status=400, code="invalid_query_parameter")

        page = request.GET.get("page", "1")
        limit = request.GET.get("limit", "10")
        try:
            page_number = int(page)
            page_size = int(limit)
        except (TypeError, ValueError):
            return api_error_response(
                "Pagination values must be integers.",
                status=400,
                code="invalid_pagination",
                details={"page": page, "limit": limit},
            )

        if page_number < 1 or page_size < 1:
            return api_error_response(
                "Pagination values must be greater than zero.",
                status=400,
                code="invalid_pagination",
                details={"page": page_number, "limit": page_size},
            )

        paginator = Paginator(records, page_size)
        try:
            page_obj = paginator.page(page_number)
        except EmptyPage:
            return api_error_response(
                "Requested page is out of range.",
                status=404,
                code="page_not_found",
                details={"page": page_number, "total_pages": paginator.num_pages},
            )

        return JsonResponse(
            {
                "count": paginator.count,
                "page": page_obj.number,
                "limit": page_size,
                "total_pages": paginator.num_pages,
                "has_next": page_obj.has_next(),
                "has_previous": page_obj.has_previous(),
                "next_page": page_obj.next_page_number() if page_obj.has_next() else None,
                "previous_page": page_obj.previous_page_number() if page_obj.has_previous() else None,
                "results": [serialize_record(record) for record in page_obj.object_list],
                "filters": {
                    "type": request.GET.get("type") or request.GET.get("record_type"),
                    "category": request.GET.get("category"),
                    "category_name": request.GET.get("category_name"),
                    "owner": request.GET.get("owner"),
                    "date": request.GET.get("date"),
                    "start_date": request.GET.get("start_date"),
                    "end_date": request.GET.get("end_date"),
                    "search": request.GET.get("search"),
                    "sort": request.GET.get("sort"),
                },
                "allowed_sort_fields": sorted(RECORD_SORT_FIELDS.keys()),
            }
        )


class DashboardSummaryApiView(ApiAccessMixin, SummaryAccessRequiredMixin, View):
    allowed_roles = {"analyst", "admin"}

    def get(self, request, *args, **kwargs):
        summary = build_dashboard_summary(user=request.user, dashboard_scope=True)
        return JsonResponse(serialize_dashboard_summary(summary, timezone.now()))
