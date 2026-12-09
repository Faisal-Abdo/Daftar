from django import forms
from django.db import transaction
from django.template.defaultfilters import floatformat
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from expenses.models import Expense
from registration.forms import money_field

from .models import Debt, Payment


def date_input():
    return forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')


def not_in_future(value):
    if value > timezone.localdate():
        raise forms.ValidationError(_('Choose today or an earlier date'))
    return value


class DebtForm(forms.ModelForm):
    amount = money_field(_('Amount to pay back (OMR)'))

    class Meta:
        model = Debt
        fields = ['lender', 'amount', 'borrowed_on', 'due_date', 'note']
        labels = {'lender': _('Who you owe'), 'borrowed_on': _('Date borrowed'),
                  'due_date': _('Due date (optional)'), 'note': _('Note (optional)')}
        widgets = {'borrowed_on': date_input(), 'due_date': date_input()}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user
        self.fields['borrowed_on'].widget.attrs['max'] = timezone.localdate().isoformat()

    def clean_borrowed_on(self):
        return not_in_future(self.cleaned_data['borrowed_on'])

    def clean(self):
        cleaned_data = super().clean()
        borrowed, due = cleaned_data.get('borrowed_on'), cleaned_data.get('due_date')
        if borrowed and due and due < borrowed:
            self.add_error('due_date', _('The due date cannot be before the date borrowed'))
        amount = cleaned_data.get('amount')
        if amount and self.instance.pk and amount < self.instance.paid():
            self.add_error('amount', _('You have already paid %(amount)s OMR. Enter that much or more.')
                           % {'amount': floatformat(self.instance.paid(), '2g')})
        return cleaned_data


class PaymentForm(forms.ModelForm):
    amount = money_field(_('Amount (OMR)'))
    count_as_expense = forms.BooleanField(
        required=False, label=_('Count this as an expense'),
        help_text=_('Adds it to your spending for that month'))

    class Meta:
        model = Payment
        fields = ['amount', 'paid_on']
        labels = {'paid_on': _('Payment date')}
        widgets = {'paid_on': date_input()}

    def __init__(self, *args, debt, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.debt = debt
        self.fields['paid_on'].widget.attrs['max'] = timezone.localdate().isoformat()
        self.initial['count_as_expense'] = bool(self.instance.expense)

    def clean_paid_on(self):
        paid_on = not_in_future(self.cleaned_data['paid_on'])
        if paid_on < self.instance.debt.borrowed_on:
            raise forms.ValidationError(_('The payment cannot be before the date borrowed'))
        return paid_on

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        left = self.instance.debt.remaining()
        if self.instance.pk:  # the instance still holds the saved amount here
            left += self.instance.amount
        if amount > left:
            raise forms.ValidationError(_('Only %(amount)s OMR is left to pay. Enter that much or less.')
                                        % {'amount': floatformat(left, '2g')})
        return amount

    @transaction.atomic
    def save(self):
        payment = super().save(commit=False)
        counted = self.cleaned_data['count_as_expense']
        old = payment.expense
        if counted:
            expense = old or Expense(user=payment.debt.user, category='debt_repayment')
            expense.amount = payment.amount
            expense.spent_on = payment.paid_on
            expense.note = payment.debt.lender
            expense.save()
            payment.expense = expense
        else:
            payment.expense = None
        payment.save()
        if old and not counted:
            old.delete()
        return payment
