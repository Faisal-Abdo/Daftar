from django.contrib import admin

from .models import Debt, Payment

admin.site.register(Debt)
admin.site.register(Payment)
