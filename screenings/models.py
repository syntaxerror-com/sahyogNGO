from datetime import timedelta
import uuid

from django.db import models


class Screening(models.Model):
    """
    An HIV screening event for a client. NACP IV guidance calls for
    screening at least once every 6 months, so next_due_date is
    auto-computed on save unless explicitly overridden.
    """

    POSITIVE = "positive"
    NEGATIVE = "negative"
    PENDING = "pending"
    RESULT_CHOICES = [
        (POSITIVE, "Positive"),
        (NEGATIVE, "Negative"),
        (PENDING, "Pending"),
    ]

    client = models.ForeignKey(
        "clients.Client", on_delete=models.CASCADE, related_name="screenings"
    )
    date = models.DateField()
    result = models.CharField(max_length=20, choices=RESULT_CHOICES, default=PENDING)
    next_due_date = models.DateField(blank=True, null=True)
    recorded_by = models.ForeignKey(
        "accounts.StaffProfile", on_delete=models.SET_NULL, null=True, blank=True
    )
    notes = models.TextField(blank=True)

    # Generated on the worker's phone at the moment they record the
    # screening, before they necessarily have signal to submit it.
    # If the submit request times out and the phone retries once
    # connectivity returns, the same UUID lets the server recognize
    # "I already have this one" instead of creating a duplicate.
    client_uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text="Client-generated ID for offline-safe, idempotent sync.",
    )

    class Meta:
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        if not self.next_due_date:
            self.next_due_date = self.date + timedelta(days=182)  # ~6 months
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.client.pseudonymous_id} - {self.date} ({self.result})"
