from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    path('home/', views.home, name='home'),
    path('logout/', views.logoutUser, name='logout'), 
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('settings/', views.edit_preferences, name='preferences'),
    path('create-goal/', views.manage_savings_goal, name='manage_savings_goal'),
    path('manage-goal/<int:goal_id>/', views.manage_savings_goal, name='manage_savings_goal'), #the parameter(goal_id) name matches the view function
    path('delete-goals/', views.delete_goals, name='delete_goals'),
    path('goal-details/<int:goal_id>/completed/', views.toggle_goal_completed, name='toggle_goal_completed'),
    path('contribute/', views.contribute, name='contribute'),
    path('transaction/<int:transaction_id>/', views.edit_transaction, name='edit_transaction'),
    path('transaction/<int:transaction_id>/delete/', views.delete_transaction, name='delete_transaction'),
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='authentication/password_reset.html',
        email_template_name='authentication/password_reset_email.txt',
        subject_template_name='authentication/password_reset_subject.txt'), name='password_reset'),
    path('password-reset/sent/', auth_views.PasswordResetDoneView.as_view(
        template_name='authentication/password_reset_sent.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='authentication/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='authentication/password_reset_complete.html'), name='password_reset_complete'),
    path('goal-details/<int:goal_id>/', views.goal_details, name='goal_details'),
    # The Progress page is now part of Goals; old links still work
    path('progress/', RedirectView.as_view(pattern_name='manage_savings_goal'), name='progress'),
    path('wishlist/', views.manage_wishlist, name='manage_wishlist'),
    path('wishlist/<int:item_id>/', views.manage_wishlist, name='manage_wishlist'),
    path('wishlist/delete/', views.delete_wishlist_items, name='delete_wishlist_items'),
    path('wishlist/<int:item_id>/toggle/', views.toggle_wishlist_achieved, name='toggle_wishlist_achieved'),
    path('wishlist/<int:item_id>/start-saving/', views.start_saving_for_wishlist_item, name='start_saving_for_wishlist_item'),
]
