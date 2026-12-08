from copy import copy

from django.shortcuts import render, redirect, get_object_or_404
from django.template.defaultfilters import date as format_date, floatformat, pluralize
from django.urls import reverse
from django.http import HttpResponse
from django.forms import inlineformset_factory
from django.contrib.auth.forms import UserCreationForm
from .forms import CreateUserForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from .models import SavingsGoal, Contribution, WishlistItem
from .forms import SavingsGoalForm, ContributionForm, WishlistItemForm, StartSavingForm
from datetime import date, timedelta

# Create your views here.
@login_required(login_url='login')
def home(request):
    goals = list(SavingsGoal.objects.filter(user=request.user))

    if not goals:
        return render(request, 'home.html', {'has_goals': False})

    today = date.today()
    total_saved = 0
    total_target = 0
    goal_progress = []

    for g in goals:
        contributed = g.get_total_contributed()
        total_saved += contributed
        total_target += g.target_amount
        percentage = (contributed / g.target_amount * 100) if g.target_amount > 0 else 0
        goal_progress.append({'goal': g, 'percentage': percentage})

    goal_progress.sort(key=lambda gp: gp['percentage'], reverse=True)

    incomplete = [gp for gp in goal_progress if gp['percentage'] < 100]
    upcoming_goal = None
    if incomplete:
        soonest = min(incomplete, key=lambda gp: gp['goal'].target_date)['goal']
        upcoming_goal = {'goal': soonest, 'days_left': (soonest.target_date - today).days}

    overall_percentage = (total_saved / total_target * 100) if total_target > 0 else 0

    return render(request, 'home.html', {
        'has_goals': True,
        'total_saved': total_saved,
        'total_target': total_target,
        'goal_count': len(goals),
        'overall_percentage': overall_percentage,
        'goal_progress': goal_progress,
        'upcoming_goal': upcoming_goal,
    })

def register(request):
    form = CreateUserForm()
    if request.method == 'POST':
        form = CreateUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created. Log in to continue')
            return redirect('login')
    context = {'form': form}
    return render(request, 'authentication/register.html', context)

def login_view(request):
    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username= email, password= password)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Invalid email or password')
    return render(request, 'authentication/login.html', {'email': request.POST.get('email', '')})

def logoutUser(request):
    logout(request)
    return redirect('login')

@login_required(login_url='login')
def manage_savings_goal(request, goal_id=None):
    if goal_id:
        # Update or delete a specific goal
        goal = get_object_or_404(SavingsGoal, pk=goal_id, user=request.user)
    else:
        # Create a new goal
        goal = None

    if request.method == 'POST':
        form = SavingsGoalForm(request.POST, instance=goal)
        if 'delete' in request.POST:
            # Handle delete
            if goal:
                goal.delete()
            return redirect('manage_savings_goal')  # Redirect to the list or create page

        if form.is_valid():
            savings_goal = form.save(commit=False)
            if goal is None:  # Only set the user if creating a new goal
                savings_goal.user = request.user
            savings_goal.save()
            messages.success(request, 'Goal updated.' if goal else 'Goal created. You can now add a contribution.')
            return redirect('manage_savings_goal')  # Redirect to the list or create page

    else:
        form = SavingsGoalForm(instance=goal)

    # Fetch all goals for the logged-in user, applying any category filter / sort from the querystring
    goals_qs = SavingsGoal.objects.filter(user=request.user)

    selected_category = request.GET.get('category', '')
    if selected_category:
        goals_qs = goals_qs.filter(category=selected_category)

    sort_by = request.GET.get('sort', '')
    if sort_by == 'name':
        goals_qs = goals_qs.order_by('name')
    elif sort_by == 'target_date':
        goals_qs = goals_qs.order_by('target_date')

    goals = list(goals_qs)
    for g in goals:
        g.progress_percentage = (g.get_total_contributed() / g.target_amount * 100) if g.target_amount > 0 else 0

    if sort_by in ('progress_desc', 'progress_asc'):
        goals.sort(key=lambda g: g.progress_percentage, reverse=(sort_by == 'progress_desc'))

    return render(request, 'savings_goals.html', {
        'form': form,
        'goal': goal,
        'goals': goals,
        'category_choices': SavingsGoal.CATEGORY_CHOICES,
        'selected_category': selected_category,
        'sort_by': sort_by,
    })

@login_required(login_url='login')
def delete_goals(request):
    if request.method == 'POST':
        goals_to_delete = request.POST.getlist('goals_to_delete')
        goals = SavingsGoal.objects.filter(id__in=goals_to_delete, user=request.user)
        count = goals.count()
        if count and 'confirm' not in request.POST:
            items = []
            for goal in goals:
                transactions = goal.contributions.count()
                items.append((goal.name, f"{transactions} transaction{pluralize(transactions)}, "
                                         f"{floatformat(goal.get_total_contributed(), '2g')} OMR saved"))
            return render(request, 'confirm_delete.html', {
                'heading': f'Delete {items[0][0]}?' if count == 1 else f'Delete {count} goals?',
                'consequence': "The transaction history goes too. This can't be undone",
                'items': items,
                'hidden': [('goals_to_delete', goal.id) for goal in goals] + [('confirm', '1')],
                'button': f'Delete goal{pluralize(count)}',
                'cancel_url': reverse('manage_savings_goal'),
            })
        goals.delete()
        messages.success(request, f'{count} goal(s) deleted.' if count else 'No goals selected.')
    return redirect('manage_savings_goal')

# View for making contributions and viewing contributions history
@login_required(login_url='login')
def contribute(request):
    if request.method == 'POST':
        form = ContributionForm(request.POST, user=request.user)
        if form.is_valid():
            saved = form.save()
            messages.success(request, 'Transaction saved.')
            # Back to the same page, with the same goal still chosen
            return redirect(f"{reverse('contribute')}?goal={saved.savings_goal_id}")
    else:
        form = ContributionForm(user=request.user, initial={'savings_goal': request.GET.get('goal')})

    # Fetch all contributions and goals for the current user
    contributions = Contribution.objects.filter(savings_goal__user=request.user).order_by('-date')
    goals = SavingsGoal.objects.filter(user=request.user)

    return render(request, 'contribute.html', {'form': form, 'goals': goals, 'contributions': contributions})

@login_required(login_url='login')
def edit_transaction(request, transaction_id):
    transaction = get_object_or_404(Contribution, pk=transaction_id, savings_goal__user=request.user)
    # The form writes into a copy, so the page keeps describing the saved record
    form = ContributionForm(request.POST or None, instance=copy(transaction), user=request.user)
    if form.is_valid():
        saved = form.save()
        messages.success(request, 'Transaction updated.')
        return redirect('goal_details', saved.savings_goal_id)
    return render(request, 'edit_transaction.html', {'form': form, 'transaction': transaction})

@login_required(login_url='login')
def delete_transaction(request, transaction_id):
    transaction = get_object_or_404(Contribution, pk=transaction_id, savings_goal__user=request.user)
    goal = transaction.savings_goal
    balance_after = goal.get_total_contributed() - transaction.signed_amount
    blocked = balance_after < 0
    if request.method == 'POST' and not blocked:
        transaction.delete()
        messages.success(request, 'Transaction deleted.')
        return redirect('goal_details', goal.id)
    kind = transaction.get_transaction_type_display().lower()
    return render(request, 'confirm_delete.html', {
        'heading': f'Delete this {kind}?',
        'consequence': (
            f"{goal.name} would drop below zero. Delete or reduce its withdrawals first" if blocked
            else f"{goal.name} will show {floatformat(balance_after, '2g')} OMR saved. This can't be undone"),
        'items': [(f"{floatformat(transaction.amount, '2g')} OMR",
                   f"{format_date(transaction.date, 'j M Y, H:i')} · {goal.name}")],
        'button': None if blocked else f'Delete {kind}',
        'cancel_url': reverse('goal_details', args=[goal.id]),
    })

# Builds the running-balance step chart for a goal, in percentages of the plot box.
# Each transaction is one evenly spaced step, so several entries on one day stay readable.
# Gridlines sit at the 25/50/75/100% milestones of the target.
def build_contribution_chart(contributions_ascending, target):
    items = list(contributions_ascending)
    if not items:
        return None

    target = float(target)
    balances = []
    balance = 0.0
    for c in items:
        balance += float(c.amount) if c.transaction_type == Contribution.DEPOSIT else -float(c.amount)
        balances.append(round(balance, 2))

    low = min(0.0, min(balances))
    high = max(target, max(balances)) or 1.0
    top_pad = 8  # room for the current-balance label

    def y(value):
        return round(100 - (value - low) / (high - low) * (100 - top_pad), 2)

    step = 100 / (len(items) + 1)
    line = f"M0 {y(0)}"
    points, drops = [], []
    previous = 0.0
    for i, (c, balance) in enumerate(zip(items, balances)):
        x = round(step * (i + 1), 2)
        is_withdrawal = c.transaction_type == Contribution.WITHDRAWAL
        line += f" H{x} V{y(balance)}"
        if is_withdrawal:
            drops.append({'x': x, 'y1': y(previous), 'y2': y(balance)})
        points.append({
            'x': x,
            'y': y(balance),
            'is_withdrawal': is_withdrawal,
            'date': c.date,
            'show_date': len(items) <= 8 or i in (0, len(items) - 1),
            'tooltip': f"{c.date:%d %b %Y} — {'−' if is_withdrawal else '+'}{c.amount} OMR",
        })
        previous = balance
    line += " H100"

    return {
        'line': line,
        'area': f"{line} V{y(0)} H0 Z",
        'points': points,
        'drops': drops,
        'grid': [{'y': y(target * f), 'value': target * f, 'is_target': f == 1}
                 for f in (0, .25, .5, .75, 1)],
        'last_y': y(balances[-1]),
        'has_withdrawals': bool(drops),
    }

# View for displaying details of a specific goal
@login_required(login_url='login')
def goal_details(request, goal_id):
    goal = get_object_or_404(SavingsGoal, pk=goal_id, user=request.user)
    contributions = Contribution.objects.filter(savings_goal=goal).order_by('-date')
    total_contributed = goal.get_total_contributed()
    chart = build_contribution_chart(contributions.order_by('date'), goal.target_amount)
    return render(request, 'goal_details.html', {
        'goal': goal,
        'contributions': contributions,
        'total_contributed': total_contributed,
        'chart': chart,
    })

MILESTONES = [
    (100, 'Funded'),
    (75, 'Past 75%'),
    (50, 'Past halfway'),
    (25, 'Past 25%'),
]

@login_required(login_url='login')
def progress(request):
    # Fetching all savings goals for the logged-in user
    goals = SavingsGoal.objects.filter(user=request.user)
    progress_data = []
    today = date.today()

    for goal in goals:
        # Here is Calculating the total contributions made towards the goal (deposits minus withdrawals)
        total_contributed = goal.get_total_contributed()
        # Calculates the remaining amount needed to reach the goal
        remaining_amount = max(0, goal.target_amount - total_contributed)
        # Calculates the progress percentage
        progress_percentage = (total_contributed / goal.target_amount) * 100 if goal.target_amount > 0 else 0
        # Calculates the number of days left until the target date
        days_left = (goal.target_date - today).days

        # Picks the highest milestone threshold this goal has reached, if any
        milestone = next(
            (label for percent, label in MILESTONES if progress_percentage >= percent),
            None,
        )

        # Appendes the goal's progress data to the list
        progress_data.append({
            'goal': goal,
            'total_contributed': total_contributed,
            'remaining_amount': remaining_amount,
            'progress_percentage': progress_percentage,
            'days_left': days_left,
            'milestone': milestone,
        })

    return render(request, 'progress.html', {'progress_data': progress_data})

# View for creating/editing wishlist items and listing the user's wishlist
@login_required(login_url='login')
def manage_wishlist(request, item_id=None):
    if item_id:
        item = get_object_or_404(WishlistItem, pk=item_id, user=request.user)
    else:
        item = None

    if request.method == 'POST':
        form = WishlistItemForm(request.POST, instance=item)
        if 'delete' in request.POST:
            if item:
                item.delete()
            return redirect('manage_wishlist')

        if form.is_valid():
            wishlist_item = form.save(commit=False)
            if item is None:
                wishlist_item.user = request.user
            wishlist_item.save()
            messages.success(request, 'Wishlist item updated.' if item else 'Added to your wishlist.')
            return redirect('manage_wishlist')
    else:
        form = WishlistItemForm(instance=item)

    items_qs = WishlistItem.objects.filter(user=request.user)

    selected_priority = request.GET.get('priority', '')
    if selected_priority:
        items_qs = items_qs.filter(priority=selected_priority)

    sort_by = request.GET.get('sort', '')
    priority_order = {WishlistItem.PRIORITY_HIGH: 0, WishlistItem.PRIORITY_MEDIUM: 1, WishlistItem.PRIORITY_LOW: 2}
    if sort_by == 'name':
        items = sorted(items_qs, key=lambda i: i.name.lower())
    elif sort_by == 'cost_desc':
        items = sorted(items_qs, key=lambda i: (i.estimated_cost is None, -(i.estimated_cost or 0)))
    elif sort_by == 'cost_asc':
        items = sorted(items_qs, key=lambda i: (i.estimated_cost is None, (i.estimated_cost or 0)))
    else:
        items = sorted(items_qs, key=lambda i: (i.is_achieved, priority_order.get(i.priority, 1)))

    return render(request, 'wishlist.html', {
        'form': form,
        'item': item,
        'items': items,
        'priority_choices': WishlistItem.PRIORITY_CHOICES,
        'selected_priority': selected_priority,
        'sort_by': sort_by,
    })

@login_required(login_url='login')
def delete_wishlist_items(request):
    if request.method == 'POST':
        items_to_delete = request.POST.getlist('items_to_delete')
        items = WishlistItem.objects.filter(id__in=items_to_delete, user=request.user)
        count = items.count()
        items.delete()
        messages.success(request, f'{count} item(s) deleted.' if count else 'No items selected.')
    return redirect('manage_wishlist')

@login_required(login_url='login')
def toggle_wishlist_achieved(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(WishlistItem, pk=item_id, user=request.user)
        item.is_achieved = not item.is_achieved
        item.save()
        messages.success(request, 'Wishlist item updated.')
    return redirect('manage_wishlist')

# Lets the user review/adjust the target amount and date before turning a wishlist
# item into a real savings goal, rather than silently picking defaults for them.
@login_required(login_url='login')
def start_saving_for_wishlist_item(request, item_id):
    item = get_object_or_404(WishlistItem, pk=item_id, user=request.user)
    if item.linked_goal:
        return redirect('manage_wishlist')

    if request.method == 'POST':
        form = StartSavingForm(request.POST)
        if form.is_valid():
            goal = SavingsGoal.objects.create(
                user=request.user,
                name=form.cleaned_data['name'],
                category=form.cleaned_data['category'],
                target_amount=form.cleaned_data['target_amount'],
                target_date=form.cleaned_data['target_date'],
            )
            item.linked_goal = goal
            item.save()
            messages.success(request, 'Savings goal created from your wishlist item.')
            return redirect('manage_wishlist')
    else:
        form = StartSavingForm(initial={
            'name': item.name,
            'category': 'other',
            'target_amount': item.estimated_cost or 0,
            'target_date': date.today() + timedelta(days=90),
        })

    return render(request, 'start_saving.html', {'form': form, 'item': item})
