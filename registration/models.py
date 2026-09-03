from django.db import models
from django.db.models import Sum, Case, When, F
from django.core.validators import MinValueValidator

# My models/database are here.

from django.contrib.auth.models import User

class SavingsGoal(models.Model):
    CATEGORY_CHOICES = [
        ('travel', 'Travel'),
        ('emergency_fund', 'Emergency Fund'),
        ('electronics', 'Electronics'),
        ('education', 'Education'),
        ('home', 'Home'),
        ('vehicle', 'Vehicle'),
        ('health', 'Health'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='savings_goals')
    name = models.CharField(max_length=50)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    target_amount = models.DecimalField(max_digits=10, decimal_places=2)
    target_date = models.DateField()

#just a string representation:
    def __str__(self):
        return self.name

    def get_total_contributed(self):
        """Net amount saved towards this goal: deposits minus withdrawals."""
        result = self.contributions.aggregate(
            total=Sum(
                Case(
                    When(transaction_type=Contribution.WITHDRAWAL, then=-F('amount')),
                    default=F('amount'),
                    output_field=models.DecimalField(max_digits=10, decimal_places=2),
                )
            )
        )['total']
        return result or 0

# Model to represent a contribution to (or withdrawal from) a savings goal
class Contribution(models.Model):
    DEPOSIT = 'deposit'
    WITHDRAWAL = 'withdrawal'
    TRANSACTION_TYPE_CHOICES = [
        (DEPOSIT, 'Deposit'),
        (WITHDRAWAL, 'Withdrawal'),
    ]

    savings_goal = models.ForeignKey(SavingsGoal, related_name='contributions', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPE_CHOICES, default=DEPOSIT)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_transaction_type_display()} of {self.amount} for {self.savings_goal.name} on {self.date}"
