from rest_framework import serializers

from core.scoping import check_site

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    site_name = serializers.CharField(source="site.name", read_only=True)

    class Meta:
        model = Client
        fields = [
            "id", "pseudonymous_id", "site", "site_name",
            "enrollment_date", "art_registered", "is_active", "notes",
        ]
        read_only_fields = ["enrollment_date"]

    def validate_site(self, value):
        check_site(self.context["request"], value.id)
        return value
