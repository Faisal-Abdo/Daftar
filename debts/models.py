from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from expenses.models import money_column


class Debt(models.Model):
    """Money the user owes. `amount` is the whole sum to pay back; no interest is calculated."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='debts')
    lender = models.CharField(max_length=80)
    amount = money_column()
    borrowed_on = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    note = models.CharField(max_length=100, blank=True)

    class Meta:
        # Soonest due first; debts without a date come last
        ordering = [models.F('due_date').asc(nulls_last=True), 'borrowed_on', 'id']

    def __str__(self):
        return f'{self.amount} owed to {self.lender}'

    def paid(self):
        # Summed in Python so decimals stay exact (SQLite would add them as floats)
        return sum(payment.amount for payment in self.payments.all())

    def remaining(self):
        return max(0, self.amount - self.paid())


class Payment(models.Model):
    debt = models.ForeignKey(Debt, on_delete=models.CASCADE, related_name='payments')
    amount = money_column()
    paid_on = models.DateField(default=timezone.localdate)
    # Set when the user also counted this payment as spending
    expense = models.OneToOneField('expenses.Expense', on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='debt_payment')

    class Meta:
        ordering = ['-paid_on', '-id']

    def __str__(self):
        return f'{self.amount} to {self.debt.lender} on {self.paid_on}'
