from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.forms import inlineformset_factory
from django.contrib.auth.forms import UserCreationForm
from .forms import CreateUserForm
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from .models import SavingsGoal, Contribution, WishlistItem
from .forms import SavingsGoalForm, ContributionForm, WishlistItemForm, StartSavingForm
from datetime import date, timedelta
import math

RING_RADIUS = 50
RING_CIRCUMFERENCE = round(2 * math.pi * RING_RADIUS, 2)

# Create your views here.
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
        chart = build_contribution_chart(Contribution.objects.filter(savings_goal=g).order_by('date'))
        goal_progress.append({'goal': g, 'percentage': percentage, 'chart': chart})

    goal_progress.sort(key=lambda gp: gp['percentage'], reverse=True)

    incomplete = [gp for gp in goal_progress if gp['percentage'] < 100]
    upcoming_goal = None
    if incomplete:
        soonest = min(incomplete, key=lambda gp: gp['goal'].target_date)['goal']
        upcoming_goal = {'goal': soonest, 'days_left': (soonest.target_date - today).days}

    overall_percentage = (total_saved / total_target * 100) if total_target > 0 else 0
    ring_percentage_clamped = float(min(max(overall_percentage, 0), 100))
    ring_dashoffset = round(RING_CIRCUMFERENCE * (1 - ring_percentage_clamped / 100), 2)

    return render(request, 'home.html', {
        'has_goals': True,
        'total_saved': total_saved,
        'total_target': total_target,
        'goal_count': len(goals),
        'overall_percentage': overall_percentage,
        'goal_progress': goal_progress,
        'upcoming_goal': upcoming_goal,
        'ring_radius': RING_RADIUS,
        'ring_circumference': RING_CIRCUMFERENCE,
        'ring_dashoffset': ring_dashoffset,
    })

def register(request):
    form = CreateUserForm()
    if request.method == 'POST':
        form = CreateUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully')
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
    return render(request, 'authentication/login.html')

def logoutUser(request):
    logout(request)
    return redirect('login')

def manage_savings_goal(request, goal_id=None):
    if goal_id:
        # Update or delete a specific goal
        goal = get_object_or_404(SavingsGoal, pk=goal_id)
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
        'goals': goals,
        'category_choices': SavingsGoal.CATEGORY_CHOICES,
        'selected_category': selected_category,
        'sort_by': sort_by,
    })

def delete_goals(request):
    if request.method == 'POST':
        goals_to_delete = request.POST.getlist('goals_to_delete')
        SavingsGoal.objects.filter(id__in=goals_to_delete).delete()
    return redirect('manage_savings_goal')

# View for making contributions and viewing contributions history
def contribute(request):
    if request.method == 'POST':
        form = ContributionForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('contribute')  # Redirect to the same page after contributing
    else:
        form = ContributionForm(user=request.user)

    # Fetch all contributions and goals for the current user
    contributions = Contribution.objects.filter(savings_goal__user=request.user).order_by('-date')
    goals = SavingsGoal.objects.filter(user=request.user)

    return render(request, 'contribute.html', {'form': form, 'goals': goals, 'contributions': contributions})

# Builds a diverging bar chart (deposits above the baseline, withdrawals below) for
# a goal's contribution history. Direction — not color — carries deposit/withdrawal
# identity, since red/green alone isn't reliably distinguishable for CVD readers.
CHART_WIDTH = 600
CHART_TOP_PAD = 20
CHART_PLOT_HEIGHT = 120
CHART_BOTTOM_PAD = 20
CHART_HEIGHT = CHART_TOP_PAD + CHART_PLOT_HEIGHT + CHART_BOTTOM_PAD

def build_contribution_chart(contributions_ascending):
    items = list(contributions_ascending)
    if not items:
        return None

    amounts = [
        float(c.amount) if c.transaction_type == Contribution.DEPOSIT else -float(c.amount)
        for c in items
    ]
    max_pos = max([a for a in amounts if a > 0], default=0)
    max_neg = max([-a for a in amounts if a < 0], default=0)
    total_range = max_pos + max_neg or 1

    pixels_per_unit = CHART_PLOT_HEIGHT / total_range
    baseline_y = CHART_TOP_PAD + max_pos * pixels_per_unit

    n = len(items)
    band_width = CHART_WIDTH / n
    bar_width = min(24, band_width * 0.6)

    bars = []
    for c, amount in zip(items, amounts):
        is_withdrawal = amount < 0
        height = max(abs(amount) * pixels_per_unit, 1)
        bars.append({
            'x': None,  # filled in below once we know the index
            'y': baseline_y - height if not is_withdrawal else baseline_y,
            'width': round(bar_width, 1),
            'height': round(height, 1),
            'is_withdrawal': is_withdrawal,
            'tooltip': f"{c.date:%d %b %Y} — {'−' if is_withdrawal else '+'}{c.amount} OMR",
        })
    for i, bar in enumerate(bars):
        bar['x'] = round(band_width * i + (band_width - bar_width) / 2, 1)
        bar['y'] = round(bar['y'], 1)

    last_bar = bars[-1]
    last_amount = amounts[-1]
    if last_bar['is_withdrawal']:
        last_label_y = round(last_bar['y'] + last_bar['height'] + 14, 1)
    else:
        last_label_y = round(last_bar['y'] - 6, 1)

    # Keep the label inside the viewBox regardless of how many bars there are —
    # a centered label on the last bar would otherwise run off the right edge.
    bar_center_x = last_bar['x'] + last_bar['width'] / 2
    label_margin = 60
    if bar_center_x > CHART_WIDTH - label_margin:
        last_label_x, last_label_anchor = CHART_WIDTH - 2, 'end'
    elif bar_center_x < label_margin:
        last_label_x, last_label_anchor = 2, 'start'
    else:
        last_label_x, last_label_anchor = round(bar_center_x, 1), 'middle'

    return {
        'bars': bars,
        'baseline_y': round(baseline_y, 1),
        'width': CHART_WIDTH,
        'height': CHART_HEIGHT,
        'has_withdrawals': max_neg > 0,
        'has_deposits': max_pos > 0,
        'last_label': f"{'−' if last_amount < 0 else '+'}{items[-1].amount} OMR",
        'last_label_x': last_label_x,
        'last_label_y': last_label_y,
        'last_label_anchor': last_label_anchor,
    }

# View for displaying details of a specific goal
def goal_details(request, goal_id):
    goal = get_object_or_404(SavingsGoal, pk=goal_id)
    contributions = Contribution.objects.filter(savings_goal=goal).order_by('-date')
    total_contributed = goal.get_total_contributed()
    chart = build_contribution_chart(contributions.order_by('date'))
    return render(request, 'goal_details.html', {
        'goal': goal,
        'contributions': contributions,
        'total_contributed': total_contributed,
        'chart': chart,
    })

MILESTONES = [
    (100, '🏆', "Goal complete! You did it."),
    (75, '🔥', "75% there — the finish line is close."),
    (50, '🎉', "Halfway there!"),
    (25, '🌱', "Off to a great start — 25% saved."),
]

def progress(request):
    # Fetching all savings goals for the logged-in user
    goals = SavingsGoal.objects.filter(user=request.user)
    progress_data = []
    today = date.today()

    for goal in goals:
        # Here is Calculating the total contributions made towards the goal (deposits minus withdrawals)
        total_contributed = goal.get_total_contributed()
        # Calculates the remaining amount needed to reach the goal
        remaining_amount = goal.target_amount - total_contributed
        # Calculates the progress percentage
        progress_percentage = (total_contributed / goal.target_amount) * 100 if goal.target_amount > 0 else 0
        # Calculates the number of days left until the target date
        days_left = (goal.target_date - today).days

        # Picks the highest milestone threshold this goal has reached, if any
        milestone = next(
            ({'percent': percent, 'emoji': emoji, 'message': message}
             for percent, emoji, message in MILESTONES if progress_percentage >= percent),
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
        'items': items,
        'priority_choices': WishlistItem.PRIORITY_CHOICES,
        'selected_priority': selected_priority,
        'sort_by': sort_by,
    })

def delete_wishlist_items(request):
    if request.method == 'POST':
        items_to_delete = request.POST.getlist('items_to_delete')
        WishlistItem.objects.filter(id__in=items_to_delete, user=request.user).delete()
    return redirect('manage_wishlist')

def toggle_wishlist_achieved(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(WishlistItem, pk=item_id, user=request.user)
        item.is_achieved = not item.is_achieved
        item.save()
    return redirect('manage_wishlist')

# Lets the user review/adjust the target amount and date before turning a wishlist
# item into a real savings goal, rather than silently picking defaults for them.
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
            return redirect('manage_wishlist')
    else:
        form = StartSavingForm(initial={
            'name': item.name,
            'category': 'other',
            'target_amount': item.estimated_cost or 0,
            'target_date': date.today() + timedelta(days=90),
        })

    return render(request, 'start_saving.html', {'form': form, 'item': item})