from django.contrib import admin

from .models import Bread, Customer, DailyDefaults, Order


@admin.register(Bread)
class BreadAdmin(admin.ModelAdmin):
    list_display = ("name", "position")
    list_editable = ("position",)


admin.site.register([Customer, DailyDefaults, Order])
