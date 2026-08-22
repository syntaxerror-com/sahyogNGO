from django.contrib import admin

from .models import Screening


@admin.register(Screening)
class ScreeningAdmin(admin.ModelAdmin):
    list_display = ["client", "date", "result", "next_due_date", "recorded_by"]
    list_filter = ["result"]
