from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.forms import inlineformset_factory
from django.contrib.auth.forms import UserCreationForm
from .forms import CreateUserForm
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout 
from .models import SavingsGoal, Contribution, WishlistItem
from .forms import SavingsGoalForm, ContributionForm, WishlistItemForm
from datetime import date, timedelta

# Create your views here.
def home(request):
    return render(request, 'home.html')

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

    # Fetch all goals for the logged-in user
    goals = SavingsGoal.objects.filter(user=request.user)

    return render(request, 'savings_goals.html', {'form': form, 'goals': goals})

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

# View for displaying details of a specific goal
def goal_details(request, goal_id):
    goal = get_object_or_404(SavingsGoal, pk=goal_id)
    contributions = Contribution.objects.filter(savings_goal=goal).order_by('-date')
    total_contributed = goal.get_total_contributed()
    return render(request, 'goal_details.html', {'goal': goal, 'contributions': contributions, 'total_contributed': total_contributed})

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

        # Appendes the goal's progress data to the list
        progress_data.append({
            'goal': goal,
            'total_contributed': total_contributed,
            'remaining_amount': remaining_amount,
            'progress_percentage': progress_percentage,
            'days_left': days_left,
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

    priority_order = {WishlistItem.PRIORITY_HIGH: 0, WishlistItem.PRIORITY_MEDIUM: 1, WishlistItem.PRIORITY_LOW: 2}
    items = sorted(
        WishlistItem.objects.filter(user=request.user),
        key=lambda i: (i.is_achieved, priority_order.get(i.priority, 1)),
    )

    return render(request, 'wishlist.html', {'form': form, 'items': items})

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

# Converts a wishlist item into a real savings goal so the user can start tracking contributions
def start_saving_for_wishlist_item(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(WishlistItem, pk=item_id, user=request.user)
        if not item.linked_goal:
            goal = SavingsGoal.objects.create(
                user=request.user,
                name=item.name,
                category='other',
                target_amount=item.estimated_cost or 0,
                target_date=date.today() + timedelta(days=90),
            )
            item.linked_goal = goal
            item.save()
    return redirect('manage_wishlist')