from django.contrib import admin

from .models import ServiceLog


@admin.register(ServiceLog)
class ServiceLogAdmin(admin.ModelAdmin):
    list_display = ["client", "service_type", "date", "worker"]
    list_filter = ["service_type"]
