from django.contrib import admin

from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ["pseudonymous_id", "site", "enrollment_date", "art_registered", "is_active"]
    list_filter = ["site", "art_registered", "is_active"]
    search_fields = ["pseudonymous_id"]
