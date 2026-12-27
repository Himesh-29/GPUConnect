"""Celery tasks for computing job matchmaking and dispatch."""
from datetime import timedelta

from asgiref.sync import async_to_sync
from celery import shared_task
from channels.layers import get_channel_layer
from django.db import transaction
from django.utils import timezone

from .models import Job, Node
from .utils import db_retry


@shared_task
@db_retry(max_attempts=5)
def find_node_for_job(job_id):
    """Find the best available node for a job (simplified matchmaking)."""
    try:
        job = Job.objects.get(id=job_id)
        if job.status != 'PENDING':
            return None

        # Check active nodes with heartbeat in last 30s
        cutoff = timezone.now() - timedelta(seconds=30)
        node = Node.objects.filter(
            is_active=True, last_heartbeat__gte=cutoff
        ).first()

        if node:
            channel_layer = get_channel_layer()
            payload = {
                "type": "send_job",
                "job": {
                    "id": job.id,
                    "task_type": job.task_type,
                    "input_data": job.input_data,
                },
            }
            group_name = f"user_{node.owner.id}_nodes"
            with transaction.atomic():
                job.node = node
                job.status = 'RUNNING'
                job.save()
                transaction.on_commit(
                    lambda: async_to_sync(channel_layer.group_send)(group_name, payload)
                )
            return f"Assigned Job {job.id} to Node {node.node_id}"

        return "No nodes available"

    except Job.DoesNotExist:
        return "Job not found"
