from django.contrib import admin
from .models import SavingsGoal, WishlistItem

# Register your models here.

admin.site.register(SavingsGoal)
admin.site.register(WishlistItem)