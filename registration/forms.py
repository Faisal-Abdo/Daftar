from datetime import date
from decimal import Decimal

from django import forms
from django.db.models import Q
from django.template.defaultfilters import floatformat
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.forms import ModelForm
from django.utils.translation import gettext_lazy as _

from .models import SavingsGoal, Contribution, Preferences, WishlistItem

def money_field(label, error=_('Enter an amount above 0'), **kwargs):
    return forms.DecimalField(
        label=label, max_digits=10, decimal_places=2, min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'inputmode': 'decimal'}),
        error_messages={'min_value': error}, **kwargs)


class CreateUserForm(UserCreationForm):
    # Login is by email, so every account needs one of its own
    email = forms.EmailField(required=True)

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_('An account with this email already exists'))
        return email

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class PreferencesForm(forms.ModelForm):
    monthly_target = money_field(
        _('Monthly saving target (OMR, optional)'), error=_('Enter a target above 0, or leave it empty'), required=False,
        help_text=_('Deposits to any goal count. Leave it empty for no target'))

    class Meta:
        model = Preferences
        fields = ['salary_day', 'monthly_target']
        labels = {'salary_day': _('Payday')}
        help_texts = {'salary_day': _('Day of the month, 1 to 28. Choose 1 for calendar months')}


class SavingsGoalForm(forms.ModelForm):
    target_amount = money_field(_('Target amount (OMR)'), error=_('Enter a target above 0'))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        saved_date = self.instance.target_date
        # An overdue goal keeps its date, so the picker must not block it
        if not saved_date or saved_date >= date.today():
            self.fields['target_date'].widget.attrs['min'] = date.today().isoformat()

    def clean_target_date(self):
        target = self.cleaned_data['target_date']
        if target < date.today() and target != self.instance.target_date:
            raise forms.ValidationError(_('Choose today or a later date'))
        return target

    class Meta:
        model = SavingsGoal
        fields = ['name', 'category', 'target_amount', 'target_date']
        labels = {'name': _('Name'), 'category': _('Category'), 'target_date': _('Target date')}
        widgets = {
            'target_date': forms.DateInput(attrs={'type': 'date'}),
        }

# Form for making a contribution to, or withdrawal from, a savings goal
class ContributionForm(forms.ModelForm):
    amount = money_field(_('Amount (OMR)'))

    class Meta:
        model = Contribution
        fields = ['savings_goal', 'transaction_type', 'amount']
        labels = {'savings_goal': _('Savings goal'), 'transaction_type': _('Transaction type')}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(ContributionForm, self).__init__(*args, **kwargs)
        if user:
            # Only the user's open goals, plus the one an edited transaction already belongs to
            self.fields['savings_goal'].queryset = SavingsGoal.objects.filter(
                Q(completed_on=None) | Q(pk=self.instance.savings_goal_id), user=user)
        goal_field = self.fields['savings_goal']
        goal_field.empty_label = _('Choose a goal')
        # The balance is on show while choosing, which matters most for withdrawals
        goal_field.label_from_instance = lambda goal: (
            _('%(name)s (%(amount)s Omani rials saved)')
            % {'name': goal.name, 'amount': floatformat(goal.get_total_contributed(), '2g')})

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
                self.add_error('amount', _('Only %(amount)s OMR is saved towards %(goal)s. Enter that much or less.')
                               % {'amount': floatformat(saved_so_far, '2g'), 'goal': goal.name})
        elif saved_so_far + amount < 0:
            self.add_error('amount', _('%(goal)s has withdrawals that need at least %(amount)s OMR here.')
                           % {'goal': goal.name, 'amount': floatformat(-saved_so_far, '2g')})

        if old and old.savings_goal_id != goal.pk:
            left_behind = old.savings_goal.get_total_contributed() - old.signed_amount
            if left_behind < 0:
                self.add_error('savings_goal', _('Moving this would leave %(goal)s below zero.')
                               % {'goal': old.savings_goal.name})
        return cleaned_data


class WishlistItemForm(forms.ModelForm):
    class Meta:
        model = WishlistItem
        fields = ['name', 'estimated_cost', 'priority', 'link', 'notes']
        labels = {'name': _('Name'), 'estimated_cost': _('Estimated cost (OMR)'), 'priority': _('Priority'),
                  'link': _('Link'), 'notes': _('Notes')}
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
            'link': forms.URLInput(attrs={'placeholder': 'https://...'}),
        }


# Form for turning a wishlist item into a savings goal. `monthly_amount` isn't
# saved anywhere — it only drives the live target-date suggestion in the template;
# the user can override target_date (or any other field) before submitting.
class StartSavingForm(forms.Form):
    name = forms.CharField(max_length=50, label=_('Name'))
    category = forms.ChoiceField(choices=SavingsGoal.CATEGORY_CHOICES, label=_('Category'))
    target_amount = money_field(_('Target amount (OMR)'), error=_('Enter a target above 0'))
    monthly_amount = money_field(
        _('Monthly saving (OMR, optional)'), required=False,
        help_text=_('Sets a suggested target date, which you can change'),
    )
    target_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label=_('Target date'))

    def clean_target_date(self):
        target = self.cleaned_data['target_date']
        if target < date.today():
            raise forms.ValidationError(_('Choose today or a later date'))
        return target
