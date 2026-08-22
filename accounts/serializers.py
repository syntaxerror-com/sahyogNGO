from rest_framework import serializers

from .models import StaffProfile


class StaffProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    site_name = serializers.CharField(source="site.name", read_only=True, default=None)

    class Meta:
        model = StaffProfile
        fields = ["id", "username", "role", "site", "site_name"]
        read_only_fields = ["role", "site"]  # role/site changes go through admin, not self-service
