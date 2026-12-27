"""Models for the computing module — GPU nodes and inference jobs."""
from django.conf import settings
from decimal import Decimal

from django.db import models


class Node(models.Model):
    """A registered GPU node that can serve inference jobs."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    node_id = models.CharField(max_length=100, primary_key=True)
    name = models.CharField(max_length=100)
    gpu_info = models.JSONField(default=dict)
    is_active = models.BooleanField(default=False)
    last_heartbeat = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.node_id})"

class ChatSession(models.Model):
    """A chat session containing a chronological list of jobs."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='sessions',
        on_delete=models.CASCADE,
    )
    name = models.CharField(max_length=255, default='New Chat')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ChatSession {self.id}: {self.name}"


class Job(models.Model):
    """An inference or training job submitted by a consumer."""
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('RUNNING', 'Running'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    )
    session = models.ForeignKey(
        ChatSession, related_name='jobs',
        on_delete=models.CASCADE, null=True, blank=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='jobs',
        on_delete=models.CASCADE,
    )
    node = models.ForeignKey(
        Node, related_name='jobs',
        on_delete=models.SET_NULL, null=True, blank=True,
    )
    task_type = models.CharField(max_length=50)  # e.g., "inference"
    input_data = models.JSONField()  # e.g., {"prompt": "...", "model": "llama3.2:latest", "stream": True}
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='PENDING',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(null=True, blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True)

    def __str__(self):
        return f"Job {self.id} - {self.status}"


class GlobalConfig(models.Model):
    """Singleton DB-backed global configuration (pricing, node heartbeat, etc.)."""

    base_job_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("1.00")
    )
    stream_surcharge = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.05")
    )
    provider_share = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("1.00")
    )
    keep_alive_interval = models.PositiveIntegerField(default=15)
    node_stale_threshold_seconds = models.PositiveIntegerField(default=45)

    def __str__(self) -> str:
        return (
            f"GlobalConfig(base={self.base_job_cost}, "
            f"stream=+{self.stream_surcharge}, provider={self.provider_share}, "
            f"keep_alive={self.keep_alive_interval}s, stale={self.node_stale_threshold_seconds}s)"
        )
