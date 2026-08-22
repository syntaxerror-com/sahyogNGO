from rest_framework import viewsets

from core.permissions import IsCoordinatorOrAdmin, IsSiteScopedStaff
from .models import Site
from .serializers import SiteSerializer


class SiteViewSet(viewsets.ModelViewSet):
    """
    Any staff member can list/view sites (they need to know where they
    work). Only coordinators/admins can create, edit, or deactivate one.
    """

    queryset = Site.objects.all()
    serializer_class = SiteSerializer
    permission_classes = [IsSiteScopedStaff]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy"):
            return [IsCoordinatorOrAdmin()]
        return super().get_permissions()
