from django.contrib import admin

from .models import Site


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ["name", "site_type", "area", "is_active"]
    list_filter = ["site_type", "is_active"]
