from decimal import Decimal

from django.db import models
from django.db.models import Sum, Case, When, F
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils.translation import gettext_lazy as _, pgettext_lazy

# My models/database are here.

from django.contrib.auth.models import User

class SavingsGoal(models.Model):
    CATEGORY_CHOICES = [
        ('travel', _('Travel')),
        ('emergency_fund', _('Emergency Fund')),
        ('electronics', _('Electronics')),
        ('education', _('Education')),
        ('home', pgettext_lazy('savings category', 'Home')),
        ('vehicle', _('Vehicle')),
        ('health', _('Health')),
        ('other', _('Other')),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='savings_goals')
    name = models.CharField(max_length=50)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    target_amount = models.DecimalField(max_digits=10, decimal_places=2)
    target_date = models.DateField()
    # Set once the goal has served its purpose, so spending it no longer undoes the progress
    completed_on = models.DateField(null=True, blank=True)

#just a string representation:
    def __str__(self):
        return self.name

    def percentage_of_target(self, contributed):
        """Whole percent, rounded down so 99.6% never reads as funded."""
        if self.completed_on:
            return 100
        return int(contributed * 100 // self.target_amount) if self.target_amount > 0 else 0

    def remaining(self, contributed):
        return 0 if self.completed_on else max(0, self.target_amount - contributed)

    def reached_target(self):
        """True if the balance has been at or above the target at any point."""
        balance = 0
        for contribution in self.contributions.order_by('date', 'id'):
            balance += contribution.signed_amount
            if balance >= self.target_amount:
                return True
        return False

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
        # SQLite sums as floats; round so 0.10 + 0.20 - 0.30 is exactly zero
        return round(result, 2) if result else 0

class Preferences(models.Model):
    """A user's own payday and monthly saving target. No row means the defaults."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    # Up to 28, so the day exists in every month; 1 means plain calendar months
    salary_day = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(28)])
    monthly_target = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True,
                                         validators=[MinValueValidator(Decimal('0.01'))])

    @classmethod
    def of(cls, user):
        return cls.objects.filter(user=user).first() or cls(user=user)

    def __str__(self):
        return f'Preferences of {self.user}'


# Model to represent a contribution to (or withdrawal from) a savings goal
class Contribution(models.Model):
    DEPOSIT = 'deposit'
    WITHDRAWAL = 'withdrawal'
    TRANSACTION_TYPE_CHOICES = [
        (DEPOSIT, _('Deposit')),
        (WITHDRAWAL, _('Withdrawal')),
    ]

    savings_goal = models.ForeignKey(SavingsGoal, related_name='contributions', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPE_CHOICES, default=DEPOSIT)
    date = models.DateTimeField(auto_now_add=True)

    @property
    def signed_amount(self):
        """Effect on the goal's balance."""
        return -self.amount if self.transaction_type == self.WITHDRAWAL else self.amount

    def __str__(self):
        return f"{self.get_transaction_type_display()} of {self.amount} for {self.savings_goal.name} on {self.date}"


# Model to represent an item the user wishes to buy/save for, before it becomes a formal savings goal
class WishlistItem(models.Model):
    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, _('Low')),
        (PRIORITY_MEDIUM, _('Medium')),
        (PRIORITY_HIGH, _('High')),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    name = models.CharField(max_length=100)
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    link = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    is_achieved = models.BooleanField(default=False)
    linked_goal = models.ForeignKey(SavingsGoal, on_delete=models.SET_NULL, null=True, blank=True, related_name='wishlist_items')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_achieved', '-created_at']

    def __str__(self):
        return self.name
