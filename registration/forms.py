from decimal import Decimal

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.forms import ModelForm

from .models import SavingsGoal, Contribution, WishlistItem

class CreateUserForm(UserCreationForm):
    # Login is by email, so every account needs one of its own
    email = forms.EmailField(required=True)

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists')
        return email

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class SavingsGoalForm(forms.ModelForm):
    target_amount = forms.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        error_messages={'min_value': 'Enter a target above 0'})

    class Meta:
        model = SavingsGoal
        fields = ['name', 'category', 'target_amount', 'target_date']
        widgets = {
            'target_date': forms.DateInput(attrs={'type': 'date'}),
        }

# Form for making a contribution to, or withdrawal from, a savings goal
class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ['savings_goal', 'transaction_type', 'amount']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(ContributionForm, self).__init__(*args, **kwargs)
        if user:
            # Limit the savings goal choices to those belonging to the current user
            self.fields['savings_goal'].queryset = SavingsGoal.objects.filter(user=user)

    def clean(self):
        cleaned_data = super().clean()
        goal = cleaned_data.get('savings_goal')
        amount = cleaned_data.get('amount')
        transaction_type = cleaned_data.get('transaction_type')
        if not (goal and amount and transaction_type):
            return cleaned_data

        # While editing, self.instance still holds the saved values at this point
        old = self.instance if self.instance.pk else None
        saved_so_far = goal.get_total_contributed()
        if old and old.savings_goal_id == goal.pk:
            saved_so_far -= old.signed_amount

        if transaction_type == Contribution.WITHDRAWAL:
            if amount > saved_so_far:
                raise forms.ValidationError(
                    f"You can't withdraw {amount} OMR — only {saved_so_far} OMR is saved towards '{goal.name}'."
                )
        elif saved_so_far + amount < 0:
            raise forms.ValidationError(
                f"'{goal.name}' has withdrawals that need at least {-saved_so_far} OMR here."
            )

        if old and old.savings_goal_id != goal.pk:
            left_behind = old.savings_goal.get_total_contributed() - old.signed_amount
            if left_behind < 0:
                raise forms.ValidationError(
                    f"Moving this would leave '{old.savings_goal.name}' below zero."
                )
        return cleaned_data


class WishlistItemForm(forms.ModelForm):
    class Meta:
        model = WishlistItem
        fields = ['name', 'estimated_cost', 'priority', 'link', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'link': forms.URLInput(attrs={'placeholder': 'https://...'}),
        }


# Form for turning a wishlist item into a savings goal. `monthly_amount` isn't
# saved anywhere — it only drives the live target-date suggestion in the template;
# the user can override target_date (or any other field) before submitting.
class StartSavingForm(forms.Form):
    name = forms.CharField(max_length=50)
    category = forms.ChoiceField(choices=SavingsGoal.CATEGORY_CHOICES)
    target_amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)
    monthly_amount = forms.DecimalField(
        max_digits=10, decimal_places=2, required=False, min_value=0.01,
        label='Monthly saving (optional)',
        help_text='Sets a suggested target date, which you can change',
    )
    target_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))