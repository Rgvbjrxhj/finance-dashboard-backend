from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import FinancialRecord


RECORD_SORT_FIELDS = {
    "date": "entry_date",
    "-date": "-entry_date",
    "amount": "amount",
    "-amount": "-amount",
    "created_at": "created_at",
    "-created_at": "-created_at",
    "updated_at": "updated_at",
    "-updated_at": "-updated_at",
    "category": "category__name",
    "-category": "-category__name",
    "owner": "owner__username",
    "-owner": "-owner__username",
    "type": "record_type",
    "-type": "-record_type",
}


def get_record_queryset(user=None, dashboard_scope=False):
    queryset = FinancialRecord.objects.active().select_related("category", "created_by", "owner")
    if user and getattr(user, "role", None) == "viewer":
        queryset = queryset.filter(owner=user)
    elif dashboard_scope:
        queryset = queryset.exclude(owner__role="admin")
    return queryset


def get_filtered_records(params, user=None):
    queryset = get_record_queryset(user=user)

    record_type = params.get("record_type") or params.get("type")
    category_value = params.get("category")
    category_name = params.get("category_name")
    owner = params.get("owner")
    start_date = params.get("start_date")
    end_date = params.get("end_date")
    month = params.get("date")
    search = params.get("search")
    sort = params.get("sort")

    if record_type:
        if record_type not in {"income", "expense"}:
            raise ValueError("Invalid type filter. Use income or expense.")
        queryset = queryset.filter(record_type=record_type)
    if category_value:
        if str(category_value).isdigit():
            queryset = queryset.filter(category_id=category_value)
        else:
            queryset = queryset.filter(category__name__iexact=category_value)
    if category_name:
        queryset = queryset.filter(category__name__iexact=category_name)
    if owner:
        queryset = queryset.filter(owner__username__iexact=owner)
    if month:
        month_start = date.fromisoformat(f"{month}-01")
        next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
        queryset = queryset.filter(entry_date__gte=month_start, entry_date__lt=next_month)
    if start_date:
        queryset = queryset.filter(entry_date__gte=start_date)
    if end_date:
        queryset = queryset.filter(entry_date__lte=end_date)
    if search:
        search_filters = (
            Q(notes__icontains=search)
            | Q(category__name__icontains=search)
            | Q(owner__username__icontains=search)
            | Q(owner__first_name__icontains=search)
            | Q(owner__last_name__icontains=search)
            | Q(record_type__icontains=search)
        )
        if str(search).isdigit():
            search_filters |= Q(id=search)
        queryset = queryset.filter(search_filters)
    if sort:
        sort_field = RECORD_SORT_FIELDS.get(sort)
        if not sort_field:
            allowed_values = ", ".join(RECORD_SORT_FIELDS.keys())
            raise ValueError(f"Invalid sort filter. Use one of: {allowed_values}.")
        queryset = queryset.order_by(sort_field, "-created_at")

    return queryset


def _aggregate_total(queryset):
    return queryset.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")


def _build_monthly_map(base_queryset):
    monthly_rows = (
        base_queryset.filter(entry_date__gte=timezone.now().date() - timedelta(days=365))
        .annotate(month=TruncMonth("entry_date"))
        .values("month", "record_type")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    monthly_map = {}
    for row in monthly_rows:
        key = row["month"].strftime("%b %Y")
        monthly_map.setdefault(key, {"month": key, "income": 0.0, "expense": 0.0, "net": 0.0})
        monthly_map[key][row["record_type"]] = float(row["total"])

    monthly_trends = list(monthly_map.values())
    for item in monthly_trends:
        item["net"] = round(item["income"] - item["expense"], 2)
    return monthly_trends


def _build_prediction(monthly_trends):
    next_month = (timezone.now().date().replace(day=1) + timedelta(days=32)).replace(day=1)
    recent_points = monthly_trends[-3:]

    if recent_points:
        projected_income = round(sum(point["income"] for point in recent_points) / len(recent_points), 2)
        projected_expense = round(sum(point["expense"] for point in recent_points) / len(recent_points), 2)
    else:
        projected_income = 0.0
        projected_expense = 0.0

    projected_net = round(projected_income - projected_expense, 2)
    status = "surplus" if projected_net >= 0 else "deficit"

    return {
        "month": next_month.strftime("%b %Y"),
        "income": projected_income,
        "expense": projected_expense,
        "net_balance": projected_net,
        "status": status,
        "basis_points": len(recent_points),
    }


def build_dashboard_summary(user=None, dashboard_scope=False):
    base_queryset = get_record_queryset(user=user, dashboard_scope=dashboard_scope)
    income_total = _aggregate_total(base_queryset.filter(record_type="income"))
    expense_total = _aggregate_total(base_queryset.filter(record_type="expense"))
    monthly_trends = _build_monthly_map(base_queryset)

    category_rows = (
        base_queryset.values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total", "category__name")
    )

    recent_activity = []
    for record in base_queryset[:6]:
        recent_activity.append(
            {
                "id": record.id,
                "owner": record.owner.get_full_name() or record.owner.username if record.owner else "Unassigned",
                "category": record.category.name,
                "type": record.get_record_type_display(),
                "amount": float(record.amount),
                "date": record.entry_date.strftime("%Y-%m-%d"),
                "notes": record.notes,
            }
        )

    return {
        "total_income": income_total,
        "total_expenses": expense_total,
        "net_balance": income_total - expense_total,
        "record_count": base_queryset.count(),
        "income_expense_breakdown": [
            {"label": "Income", "total": float(income_total)},
            {"label": "Expenses", "total": float(expense_total)},
        ],
        "category_totals": [
            {"category": row["category__name"], "total": float(row["total"])} for row in category_rows
        ],
        "monthly_trends": monthly_trends,
        "prediction": _build_prediction(monthly_trends),
        "recent_activity": recent_activity,
    }
