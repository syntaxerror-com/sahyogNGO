from django.db import models


class Site(models.Model):
    TI = "ti"
    OST_HUB = "ost_hub"
    OST_SPOKE = "ost_spoke"
    SITE_TYPE_CHOICES = [
        (TI, "Targeted Intervention Site"),
        (OST_HUB, "OST Hub"),
        (OST_SPOKE, "OST Spoke"),
    ]

    name = models.CharField(max_length=150)
    site_type = models.CharField(max_length=20, choices=SITE_TYPE_CHOICES, default=TI)
    area = models.CharField(max_length=150, blank=True, help_text="e.g. Raghubir Nagar, West Delhi")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_site_type_display()})"
