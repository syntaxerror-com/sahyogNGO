from rest_framework import serializers


def check_site(request, site_id):
    profile = getattr(request.user, "profile", None)
    if profile and (profile.is_admin or profile.is_coordinator):
        return
    if profile and profile.site_id == site_id:
        return
    raise serializers.ValidationError("You can only add records for your own site.")
