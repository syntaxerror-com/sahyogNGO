from audit.models import AuditLogEntry


class SiteScopedQuerysetMixin:
    """
    Filters a viewset's queryset by the requesting staff member's site,
    unless they're an admin (who sees everything) or a coordinator
    (who also sees everything, per the original design -- coordinators
    need cross-site visibility for reporting even though they're tied
    to one site's day-to-day work).

    Subclasses must set `site_lookup` to the ORM path from the model to
    its Site FK, e.g. "" for Site itself, "site" for Client, or
    "client__site" for Screening/ServiceLog.
    """

    site_lookup = "site"

    def get_queryset(self):
        qs = super().get_queryset()
        profile = getattr(self.request.user, "profile", None)
        if profile is None:
            return qs.none()
        if profile.is_admin or profile.is_coordinator:
            return qs
        if not profile.site_id:
            return qs.none()
        filter_kwargs = {f"{self.site_lookup}_id": profile.site_id} if self.site_lookup else {"id": profile.site_id}
        return qs.filter(**filter_kwargs)


class AuditedModelViewSetMixin:
    """
    Logs every read (list/retrieve) and write (create/update/delete)
    against this viewset's model to AuditLogEntry. Used on the Client
    viewset since client records are the sensitive data in this system.
    """

    audit_model_name = None

    def _log(self, request, action, object_id):
        AuditLogEntry.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action=action,
            model_name=self.audit_model_name or self.queryset.model.__name__,
            object_id=str(object_id),
        )

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        self._log(request, AuditLogEntry.READ, "list")
        return response

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        self._log(request, AuditLogEntry.READ, kwargs.get("pk"))
        return response

    def perform_create(self, serializer):
        instance = serializer.save()
        self._log(self.request, AuditLogEntry.CREATE, instance.pk)

    def perform_update(self, serializer):
        instance = serializer.save()
        self._log(self.request, AuditLogEntry.UPDATE, instance.pk)

    def perform_destroy(self, instance):
        object_id = instance.pk
        instance.delete()
        self._log(self.request, AuditLogEntry.DELETE, object_id)


class BulkSyncMixin:
    """
    Adds POST /<resource>/sync/ for offline-first clients: a worker's
    phone can queue up records locally while it has no signal, then
    submit the whole batch in one request once connectivity returns.

    Idempotent by design -- every record submitted must carry a
    client_uuid the phone generated at the moment of data entry (not
    at submit time). If a sync request itself times out or drops mid-
    flight and the phone retries the exact same batch, records already
    saved under their client_uuid are recognized and skipped rather
    than duplicated. This is the actual mechanism that makes "spotty
    field connectivity" safe to build for -- the client can always
    retry a failed sync with no special-casing.

    Each record in the batch is evaluated independently: one bad
    record (missing field, wrong client, etc.) doesn't block the rest
    of the batch from syncing.
    """

    def sync(self, request):
        payload = request.data
        if not isinstance(payload, list):
            return self._bad_request_response("Expected a JSON list of records.")

        results = []
        for index, record in enumerate(payload):
            client_uuid = record.get("client_uuid")
            if not client_uuid:
                results.append({"index": index, "status": "error", "detail": "client_uuid is required"})
                continue

            existing = self.get_queryset().filter(client_uuid=client_uuid).first()
            if existing:
                results.append({
                    "index": index, "status": "already_synced",
                    "id": existing.pk, "client_uuid": str(client_uuid),
                })
                continue

            serializer = self.get_serializer(data=record)
            if serializer.is_valid():
                self.perform_create(serializer)
                results.append({
                    "index": index, "status": "created",
                    "id": serializer.instance.pk, "client_uuid": str(client_uuid),
                })
            else:
                results.append({
                    "index": index, "status": "error",
                    "client_uuid": str(client_uuid), "detail": serializer.errors,
                })

        return self._sync_response(results)

    @staticmethod
    def _bad_request_response(detail):
        from rest_framework.response import Response
        return Response({"detail": detail}, status=400)

    @staticmethod
    def _sync_response(results):
        from rest_framework.response import Response
        created = sum(1 for r in results if r["status"] == "created")
        already = sum(1 for r in results if r["status"] == "already_synced")
        errors = sum(1 for r in results if r["status"] == "error")
        return Response({
            "summary": {"created": created, "already_synced": already, "errors": errors},
            "results": results,
        })
