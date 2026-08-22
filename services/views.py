from rest_framework import viewsets
from rest_framework.decorators import action

from core.mixins import BulkSyncMixin, SiteScopedQuerysetMixin
from core.permissions import IsSiteScopedStaff
from .models import ServiceLog
from .serializers import ServiceLogSerializer


class ServiceLogViewSet(BulkSyncMixin, SiteScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Needle/syringe, abscess treatment, and OST dosing visit logs.
    Includes /sync/ for idempotent offline batch submission -- see
    core.mixins.BulkSyncMixin for how duplicate-safe retry works.
    """

    queryset = ServiceLog.objects.select_related("client", "client__site", "worker").all()
    serializer_class = ServiceLogSerializer
    permission_classes = [IsSiteScopedStaff]
    site_lookup = "client__site"

    @action(detail=False, methods=["post"])
    def sync(self, request):
        return super().sync(request)
