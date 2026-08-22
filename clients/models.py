from django.db import models


class Client(models.Model):
    """
    A program beneficiary, identified only by a pseudonymous ID.
    No name, phone number, or other directly identifying info is stored
    here by design -- this system tracks service delivery, not identity.
    """

    pseudonymous_id = models.CharField(
        max_length=30,
        unique=True,
        help_text="e.g. TI-DEL-0472. Assigned by site staff, not derived from any real name.",
    )
    site = models.ForeignKey("sites.Site", on_delete=models.CASCADE, related_name="clients")
    enrollment_date = models.DateField(auto_now_add=True)
    art_registered = models.BooleanField(default=False, help_text="Registered at an ART centre")
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-enrollment_date"]

    def __str__(self):
        return self.pseudonymous_id
