from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.forms import ModelForm

from .models import SavingsGoal, Contribution, WishlistItem

class CreateUserForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class SavingsGoalForm(forms.ModelForm):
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

        if goal and amount and transaction_type == Contribution.WITHDRAWAL:
            saved_so_far = goal.get_total_contributed()
            if amount > saved_so_far:
                raise forms.ValidationError(
                    f"You can't withdraw {amount} OMR — only {saved_so_far} OMR is saved towards '{goal.name}'."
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
        label='How much can you save per month? (optional)',
        help_text="We'll suggest a target date based on this — feel free to change the date yourself.",
    )
    target_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))