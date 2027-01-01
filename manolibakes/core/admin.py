from django.contrib import admin

from .models import Bread, Customer, DailyDefaults, Order

# Register your models here.
admin.site.register([Customer, Bread, DailyDefaults, Order])
