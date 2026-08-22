from django.contrib.auth.models import User
from django.db import models


class AuditLogEntry(models.Model):
    """
    Records who accessed or changed which client record and when.
    Client data here is sensitive (harm-reduction program participants),
    so every read and write against it is logged for accountability.
    """

    READ = "read"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ACTION_CHOICES = [
        (READ, "Read"),
        (CREATE, "Create"),
        (UPDATE, "Update"),
        (DELETE, "Delete"),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=50)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        who = self.user.username if self.user else "unknown"
        return f"{who} {self.action} {self.model_name}#{self.object_id} at {self.timestamp}"
