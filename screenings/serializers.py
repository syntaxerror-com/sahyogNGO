from rest_framework import serializers

from core.scoping import check_site

from .models import Screening


class ScreeningSerializer(serializers.ModelSerializer):
    client_pseudonymous_id = serializers.CharField(source="client.pseudonymous_id", read_only=True)
    site_id = serializers.IntegerField(source="client.site_id", read_only=True)
    # Model field has editable=False (keeps it out of the Django admin
    # form), but DRF's ModelSerializer treats editable=False as
    # read-only too -- declare it explicitly so /sync/ can actually
    # receive the client-generated UUID instead of silently ignoring it.
    client_uuid = serializers.UUIDField(required=True)

    class Meta:
        model = Screening
        fields = [
            "id", "client", "client_pseudonymous_id", "site_id",
            "date", "result", "next_due_date", "recorded_by", "notes",
            "client_uuid",
        ]
        read_only_fields = ["next_due_date", "recorded_by"]

    def create(self, validated_data):
        request = self.context["request"]
        profile = getattr(request.user, "profile", None)
        validated_data["recorded_by"] = profile
        return super().create(validated_data)

    def validate_client(self, value):
        check_site(self.context["request"], value.site_id)
        return value
