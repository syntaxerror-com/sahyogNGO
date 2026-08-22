import uuid

from django.db import models


class ServiceLog(models.Model):
    """
    A single service delivered to a client during a field visit --
    needle/syringe distribution, abscess treatment, or an OST dose.
    """

    NEEDLE = "needle"
    ABSCESS = "abscess"
    OST = "ost"
    SERVICE_TYPE_CHOICES = [
        (NEEDLE, "Needle/Syringe Distribution"),
        (ABSCESS, "Abscess Treatment"),
        (OST, "OST Dosing"),
    ]

    client = models.ForeignKey(
        "clients.Client", on_delete=models.CASCADE, related_name="service_logs"
    )
    worker = models.ForeignKey(
        "accounts.StaffProfile", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="service_logs",
    )
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPE_CHOICES)
    date = models.DateField(auto_now_add=True)
    notes = models.TextField(blank=True)

    # Same idempotent-sync purpose as Screening.client_uuid -- generated
    # on-device when the worker logs the visit, before it's necessarily
    # been submitted to the server.
    client_uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text="Client-generated ID for offline-safe, idempotent sync.",
    )

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.client.pseudonymous_id} - {self.get_service_type_display()} on {self.date}"
