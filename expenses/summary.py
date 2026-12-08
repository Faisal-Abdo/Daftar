from .models import CATEGORY_CHOICES, Budget, Expense


def month_summary(user, month):
    """Spending in the month containing `month`, compared with the budgets."""
    expenses = list(Expense.objects.filter(user=user, spent_on__year=month.year, spent_on__month=month.month)
                    .select_related('withdrawal__savings_goal'))
    limits = dict(Budget.objects.filter(user=user).values_list('category', 'limit'))

    categories = []
    for category, label in CATEGORY_CHOICES:
        spent = sum(e.amount for e in expenses if e.category == category)
        limit = limits.get(category)
        if not spent and limit is None:
            continue
        categories.append({
            'category': category,
            'label': label,
            'spent': spent,
            'limit': limit,
            'left': max(0, limit - spent) if limit is not None else None,
            'over': max(0, spent - limit) if limit is not None else None,
            'percentage': int(spent * 100 // limit) if limit else 0,
        })
    categories.sort(key=lambda row: row['spent'], reverse=True)

    budget = sum(limits.values())
    budgeted_spend = sum(row['spent'] for row in categories if row['limit'] is not None)
    return {
        'month': month,
        'expenses': expenses,
        'total': sum(e.amount for e in expenses),
        'categories': categories,
        # Only categories with a limit count against the budget
        'budget': budget,
        'budget_left': max(0, budget - budgeted_spend),
        'budget_over': max(0, budgeted_spend - budget),
        'budget_percentage': int(budgeted_spend * 100 // budget) if budget else 0,
    }
