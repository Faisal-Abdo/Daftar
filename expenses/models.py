from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

CATEGORY_CHOICES = [
    ('food', _('Food and groceries')),
    ('transport', _('Transport')),
    ('car_repairs', _('Car repairs')),
    ('housing', _('Housing')),
    ('bills', _('Bills')),
    ('shopping', _('Shopping')),
    ('health', _('Health')),
    ('education', _('Education')),
    ('entertainment', _('Entertainment')),
    ('travel', _('Travel')),
    ('debt_repayment', _('Debt repayments')),
    ('other', _('Other')),
]


def money_column():
    return models.DecimalField(max_digits=10, decimal_places=2,
                               validators=[MinValueValidator(Decimal('0.01'))])


class Expense(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    amount = money_column()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    spent_on = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=100, blank=True)
    # Set when the money came out of a savings goal; the goal is read from here
    withdrawal = models.OneToOneField('registration.Contribution', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='expense')

    class Meta:
        ordering = ['-spent_on', '-id']

    def __str__(self):
        return f'{self.amount} on {self.get_category_display()} ({self.spent_on})'


class Budget(models.Model):
    """A monthly limit for one category. It applies to every month."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    limit = money_column()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'category'], name='one_budget_per_category')]

    def __str__(self):
        return f'{self.get_category_display()}: {self.limit}'
