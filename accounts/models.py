from django.contrib.auth.models import User
from django.db import models


class StaffProfile(models.Model):
    """
    Extends Django's built-in User with an outreach-program role and,
    for workers/coordinators, the single site they're scoped to.
    Admins are not tied to one site and can see everything.
    """

    ROLE_WORKER = "worker"
    ROLE_COORDINATOR = "coordinator"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_WORKER, "Outreach Worker"),
        (ROLE_COORDINATOR, "Site Coordinator"),
        (ROLE_ADMIN, "Admin"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_WORKER)
    site = models.ForeignKey(
        "sites.Site",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff",
        help_text="Required for workers/coordinators. Leave blank for admins.",
    )

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_coordinator(self):
        return self.role == self.ROLE_COORDINATOR

    @property
    def is_worker(self):
        return self.role == self.ROLE_WORKER
