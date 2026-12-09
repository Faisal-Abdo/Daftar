from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from expenses.models import Expense

from .models import Debt, Payment


class DebtTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('saver', 'saver@example.com', 'pw')
        self.client.force_login(self.user, backend='django.contrib.auth.backends.ModelBackend')
        self.today = timezone.localdate()

    def debt(self, amount=300, lender='Salim', days_due=None, user=None):
        return Debt.objects.create(user=user or self.user, lender=lender, amount=amount,
                                   due_date=None if days_due is None else self.today + timedelta(days=days_due))

    def pay(self, debt, amount, url=None, as_expense=False, paid_on=None):
        data = {'amount': amount, 'paid_on': paid_on or self.today}
        if as_expense:
            data['count_as_expense'] = 'on'
        return self.client.post(url or reverse('add_payment', args=[debt.id]), data)


class DebtRecordTests(DebtTestCase):
    def post_debt(self, url=None, **changes):
        data = {'lender': 'Salim', 'amount': '300', 'borrowed_on': self.today, 'due_date': '', 'note': '', **changes}
        return self.client.post(url or reverse('add_debt'), data)

    def test_add_edit_delete(self):
        response = self.post_debt()
        debt = Debt.objects.get()
        self.assertRedirects(response, reverse('debt_details', args=[debt.id]))
        self.post_debt(reverse('edit_debt', args=[debt.id]), amount='350')
        self.assertEqual(Debt.objects.get().amount, Decimal('350'))
        url = reverse('delete_debt', args=[debt.id])
        self.assertContains(self.client.get(url), 'Delete the debt to Salim?')
        self.assertTrue(Debt.objects.exists())
        self.client.post(url)
        self.assertFalse(Debt.objects.exists())

    def test_bad_input_is_rejected(self):
        self.post_debt(amount='0')
        self.post_debt(lender='')
        self.post_debt(borrowed_on=self.today + timedelta(days=1))
        self.post_debt(due_date=self.today - timedelta(days=1))
        self.assertFalse(Debt.objects.exists())

    def test_amount_cannot_drop_below_what_is_paid(self):
        debt = self.debt()
        self.pay(debt, '200')
        self.post_debt(reverse('edit_debt', args=[debt.id]), amount='150')
        self.assertEqual(Debt.objects.get().amount, Decimal('300'))

    def test_private_to_its_owner(self):
        debt = self.debt()
        self.pay(debt, '10')
        payment = Payment.objects.get()
        other = User.objects.create_user('other', 'other@example.com', 'pw')
        self.client.force_login(other, backend='django.contrib.auth.backends.ModelBackend')
        urls = [reverse(n, args=[debt.id]) for n in ('debt_details', 'edit_debt', 'delete_debt', 'add_payment')]
        urls += [reverse(n, args=[payment.id]) for n in ('edit_payment', 'delete_payment')]
        for url in urls:
            self.assertEqual(self.client.post(url).status_code, 404, url)
        self.assertEqual(self.client.get(reverse('debts')).context['summary']['owed'], 0)
        self.client.logout()
        for url in urls + [reverse('debts'), reverse('add_debt')]:
            self.assertEqual(self.client.get(url).status_code, 302, url)


class PaymentTests(DebtTestCase):
    def test_part_payments_settle_the_debt(self):
        debt = self.debt()
        self.pay(debt, '100.10')
        self.assertEqual(debt.remaining(), Decimal('199.90'))
        self.pay(debt, '199.90')
        self.assertEqual(debt.remaining(), 0)
        summary = self.client.get(reverse('debts')).context['summary']
        self.assertEqual((summary['owed'], len(summary['open']), len(summary['settled'])), (0, 0, 1))

    def test_cannot_pay_more_than_is_left_or_in_the_future(self):
        debt = self.debt()
        self.assertContains(self.pay(debt, '301'), 'is left to pay. Enter that much or less.')
        self.pay(debt, '10', paid_on=self.today + timedelta(days=1))
        self.assertFalse(Payment.objects.exists())
        self.pay(debt, '250')
        edit = reverse('edit_payment', args=[Payment.objects.get().id])
        self.pay(debt, '300', url=edit)  # the old 250 is available again
        self.assertEqual(debt.remaining(), 0)

    def test_cannot_pay_before_the_debt_was_borrowed(self):
        debt = self.debt()
        response = self.pay(debt, '10', paid_on=self.today - timedelta(days=400), as_expense=True)
        self.assertContains(response, 'The payment cannot be before the date borrowed')
        self.assertFalse(Payment.objects.exists() or Expense.objects.exists())
        self.pay(debt, '10', paid_on=debt.borrowed_on)  # the same day is fine
        self.assertEqual(Payment.objects.count(), 1)

    def test_payment_counts_as_an_expense_only_when_asked(self):
        debt = self.debt()
        self.pay(debt, '50')
        self.assertFalse(Expense.objects.exists())
        self.pay(debt, '60', as_expense=True)
        expense = Expense.objects.get()
        self.assertEqual((expense.amount, expense.category, expense.note), (Decimal('60'), 'debt_repayment', 'Salim'))
        payment = expense.debt_payment
        edit = reverse('edit_payment', args=[payment.id])
        self.pay(debt, '70', url=edit, as_expense=True)
        self.assertEqual(Expense.objects.get().amount, Decimal('70'))
        self.pay(debt, '70', url=edit)  # unticked
        self.assertFalse(Expense.objects.exists())

    def test_expense_from_a_payment_is_changed_through_the_payment(self):
        debt = self.debt()
        self.pay(debt, '60', as_expense=True)
        expense = Expense.objects.get()
        for name in ('edit_expense', 'delete_expense'):
            response = self.client.post(reverse(name, args=[expense.id]))
            self.assertRedirects(response, reverse('edit_payment', args=[expense.debt_payment.id]))
        self.assertTrue(Expense.objects.exists())

    def test_deleting_a_payment_removes_its_expense_but_deleting_the_debt_keeps_it(self):
        debt = self.debt()
        self.pay(debt, '60', as_expense=True)
        self.client.post(reverse('delete_payment', args=[Payment.objects.get().id]))
        self.assertEqual((Payment.objects.count(), Expense.objects.count()), (0, 0))
        self.pay(debt, '60', as_expense=True)
        self.client.post(reverse('delete_debt', args=[debt.id]))
        self.assertEqual((Payment.objects.count(), Expense.objects.count()), (0, 1))


class DashboardTests(DebtTestCase):
    def test_what_you_owe_and_what_is_overdue(self):
        self.assertIsNone(self.client.get(reverse('home')).context['owing'])
        late = self.debt(100, 'Late lender', days_due=-3)
        self.debt(200, 'Later lender', days_due=30)
        self.pay(late, '40')
        owing = self.client.get(reverse('home')).context['owing']
        self.assertEqual(owing['owed'], Decimal('260'))
        self.assertEqual([(d.lender, d.days_overdue) for d in owing['overdue']], [('Late lender', 3)])
