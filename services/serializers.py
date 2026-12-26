from rest_framework import serializers

from core.scoping import check_site

from .models import ServiceLog


class ServiceLogSerializer(serializers.ModelSerializer):
    client_pseudonymous_id = serializers.CharField(source="client.pseudonymous_id", read_only=True)
    # See screenings/serializers.py ScreeningSerializer for why this
    # needs to be declared explicitly rather than left to auto-generation.
    client_uuid = serializers.UUIDField(required=True)

    class Meta:
        model = ServiceLog
        fields = [
            "id", "client", "client_pseudonymous_id", "worker",
            "service_type", "date", "notes", "client_uuid",
        ]
        read_only_fields = ["date", "worker"]

    def create(self, validated_data):
        request = self.context["request"]
        profile = getattr(request.user, "profile", None)
        validated_data["worker"] = profile
        return super().create(validated_data)

    def validate_client(self, value):
        check_site(self.context["request"], value.site_id)
        return value
