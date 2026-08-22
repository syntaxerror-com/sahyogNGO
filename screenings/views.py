from datetime import date

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.mixins import BulkSyncMixin, SiteScopedQuerysetMixin
from core.permissions import IsSiteScopedStaff
from .models import Screening
from .serializers import ScreeningSerializer


class ScreeningViewSet(BulkSyncMixin, SiteScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    HIV screening records, site-scoped like clients. Includes:
      - /due/  -- clients overdue for their next 6-month screening
      - /sync/ -- idempotent batch submission for offline field workers
    """

    queryset = Screening.objects.select_related("client", "client__site").all()
    serializer_class = ScreeningSerializer
    permission_classes = [IsSiteScopedStaff]
    site_lookup = "client__site"

    @action(detail=False, methods=["post"])
    def sync(self, request):
        return super().sync(request)

    @action(detail=False, methods=["get"])
    def due(self, request):
        """
        Returns the most recent screening per client where next_due_date
        has already passed (i.e. that client is overdue right now).
        Site-scoping from get_queryset() still applies.

        Uses a portable (non-Postgres-only) approach: for each client
        in scope, find their latest screening record's id, then filter
        those down to the ones that are overdue. distinct(field) would
        be shorter but is Postgres-specific -- this works on SQLite too.
        """
        from django.db.models import Max

        today = date.today()
        base_qs = self.filter_queryset(self.get_queryset())

        latest_dates = (
            base_qs.values("client_id").annotate(latest_date=Max("date"))
        )
        latest_pairs = {row["client_id"]: row["latest_date"] for row in latest_dates}

        latest_ids = list(
            base_qs.filter(
                client_id__in=latest_pairs.keys(),
            ).values_list("id", "client_id", "date")
        )
        latest_screening_ids = [
            sid for sid, cid, d in latest_ids if latest_pairs.get(cid) == d
        ]

        overdue = base_qs.filter(id__in=latest_screening_ids, next_due_date__lte=today)
        serializer = self.get_serializer(overdue, many=True)
        return Response(serializer.data)
