from rest_framework import viewsets

from core.mixins import AuditedModelViewSetMixin, SiteScopedQuerysetMixin
from core.permissions import IsSiteScopedStaff
from .models import Client
from .serializers import ClientSerializer


class ClientViewSet(AuditedModelViewSetMixin, SiteScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Client records, scoped by site: a worker/coordinator only sees
    clients at their assigned site; admins see all clients across
    all sites. Every read and write is audit-logged because this is
    the most sensitive data in the system.
    """

    queryset = Client.objects.select_related("site").all()
    serializer_class = ClientSerializer
    permission_classes = [IsSiteScopedStaff]
    site_lookup = "site"
    audit_model_name = "Client"
