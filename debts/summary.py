from django.utils import timezone

from .models import Debt


def with_balance(debt, today=None):
    """Attach what has been paid, what is left and how late the debt is."""
    today = today or timezone.localdate()
    debt.paid_amount = debt.paid()
    debt.left = max(0, debt.amount - debt.paid_amount)
    debt.percentage = int(debt.paid_amount * 100 // debt.amount)
    late = bool(debt.left and debt.due_date and debt.due_date < today)
    debt.days_overdue = (today - debt.due_date).days if late else 0
    return debt


def debt_summary(user):
    today = timezone.localdate()
    debts = [with_balance(d, today) for d in Debt.objects.filter(user=user).prefetch_related('payments')]
    open_debts = [d for d in debts if d.left]
    borrowed = sum(d.amount for d in open_debts)
    owed = sum(d.left for d in open_debts)
    return {
        'open': open_debts,
        'settled': [d for d in debts if not d.left],
        'owed': owed,
        'overdue': [d for d in open_debts if d.days_overdue],
        # Share of the still-open debts already paid back
        'percentage': int((borrowed - owed) * 100 // borrowed) if borrowed else 0,
    }
