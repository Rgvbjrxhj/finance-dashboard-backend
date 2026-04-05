from .models import FinancialRecord


def serialize_record(record: FinancialRecord):
    return {
        "id": record.id,
        "amount": str(record.amount),
        "type": record.record_type,
        "category": record.category.name,
        "category_id": record.category_id,
        "date": record.entry_date.isoformat(),
        "description": record.notes,
        "owner": record.owner.username if record.owner else None,
        "owner_name": record.owner.get_full_name() or record.owner.username if record.owner else None,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
    }


def serialize_dashboard_summary(summary, generated_at):
    return {
        "generated_at": generated_at.isoformat(),
        "total_income": str(summary["total_income"]),
        "total_expense": str(summary["total_expenses"]),
        "net_balance": str(summary["net_balance"]),
        "record_count": summary["record_count"],
        "category_totals": summary["category_totals"],
        "monthly_trends": summary["monthly_trends"],
        "recent_activity": summary["recent_activity"],
    }
