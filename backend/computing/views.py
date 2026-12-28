"""Views for the computing module — job submission, listing, and stats."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from config.config import GlobalConfigService
from core.mixins import SafeAPIExceptionMixin, SerializerValidationMixin
from .models import Job, Node, ChatSession
from .serializers import (
    ChatSessionRenameSerializer,
    ChatSessionSerializer,
    JobReadSerializer,
    JobSubmitSerializer,
    ProviderStatsQuerySerializer,
)

User = get_user_model()


def _node_supports_model(node: Node, model: str) -> bool:
    """Return True if *node*'s gpu_info advertises *model*."""
    info = node.gpu_info or {}
    for entry in info.get("models", []):
        name = entry.get("name") if isinstance(entry, dict) else entry
        if name == model:
            return True
    return False


def _select_target_node(other_nodes: QuerySet[Node], model: str) -> Node | None:
    """Select an active third-party node, preferring one advertising *model*."""
    nodes = list(other_nodes.order_by("-last_heartbeat", "node_id"))
    for node in nodes:
        if _node_supports_model(node, model):
            return node
    return nodes[0] if nodes else None


class JobSubmissionView(SafeAPIExceptionMixin, SerializerValidationMixin, views.APIView):
    """Submit a new GPU inference job."""
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        """Create a job, deduct credits, and dispatch to an assigned GPU node."""
        user = request.user

        data = self.get_validated_data(JobSubmitSerializer, request.data)
        prompt = data["prompt"]
        model = data["model"]
        stream = data["stream"]

        # Validate session before touching the wallet
        chat_session_id = data.get("chat_session_id")
        chat_session = None
        if chat_session_id:
            try:
                chat_session = ChatSession.objects.get(id=chat_session_id, user=user)
            except ChatSession.DoesNotExist:
                return Response(
                    {"error": "Session not found or forbidden."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # Ensure there are active nodes NOT owned by this user
        other_nodes = Node.objects.filter(is_active=True).exclude(owner=user)
        selected_node = _select_target_node(other_nodes, model)
        if selected_node is None:
            return Response(
                {"error": "No available third-party nodes. "
                 "You cannot serve your own requests."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check Balance (DB-backed base_job_cost + stream_surcharge)
        pricing = GlobalConfigService.get_pricing()
        job_cost = pricing["base_job_cost"] + (
            pricing["stream_surcharge"] if stream else Decimal("0.00")
        )
        with transaction.atomic():
            cur_user = User.objects.select_for_update().get(id=user.id)
            if cur_user.wallet_balance < job_cost:
                return Response(
                    {"error": "Insufficient funds"},
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )

            cur_user.wallet_balance -= job_cost
            cur_user.save(update_fields=['wallet_balance'])

            job = Job.objects.create(
                user=cur_user,
                node=selected_node,
                session=chat_session,
                task_type="inference",
                input_data={"prompt": prompt, "model": model, "stream": stream},
                status="PENDING",
                cost=job_cost,
            )

            # If chat session name is default, we can optionally auto-update it here
            if chat_session and chat_session.name == 'New Chat':
                chat_session.name = prompt[:30] + ('...' if len(prompt) > 30 else '')
                chat_session.save()

            # Dispatch directly to the assigned GPU provider node after commit
            channel_layer = get_channel_layer()
            payload = {
                "type": "job_dispatch",
                "job_data": {
                    "task_id": job.id,
                    "owner_id": user.id,
                    "model": model,
                    "prompt": prompt,
                    "stream": stream,
                },
            }
            node_group = f"node_{selected_node.node_id}"
            transaction.on_commit(
                lambda: async_to_sync(channel_layer.group_send)(node_group, payload)
            )

            return Response({"status": "submitted", "job_id": job.id}, status=status.HTTP_201_CREATED)


class JobDetailView(SafeAPIExceptionMixin, views.APIView):
    """Retrieve details for a single job."""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, job_id: int) -> Response:
        """Return job details if the requesting user owns the job."""
        job = get_object_or_404(Job, id=job_id)
        if job.user != request.user:
            return Response({"error": "Unauthorized"}, status=status.HTTP_403_FORBIDDEN)

        return Response(JobReadSerializer(job).data)


class JobListView(SafeAPIExceptionMixin, views.APIView):
    """List all jobs for the authenticated user."""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        """Return all jobs belonging to the authenticated user."""
        jobs = Job.objects.filter(user=request.user).order_by('-created_at')
        return Response(JobReadSerializer(jobs, many=True).data)


class ChatSessionListView(SafeAPIExceptionMixin, SerializerValidationMixin, views.APIView):
    """List and create Chat Sessions."""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        chat_sessions = ChatSession.objects.filter(user=request.user).order_by('-created_at')
        data = []
        for s in chat_sessions:
            jobs = list(s.jobs.order_by('created_at').values(
                'id', 'status', 'input_data', 'result', 'cost', 'created_at', 'completed_at'
            ))
            # Format jobs slightly
            formatted_jobs = []
            for j in jobs:
                formatted_jobs.append({
                    "id": j['id'],
                    "status": j['status'],
                    "prompt": j['input_data']['prompt'],
                    "model": j['input_data']['model'],
                    "cost": str(j['cost']),
                    "result": j['result'],
                    "created_at": j['created_at'],
                    "completed_at": j['completed_at'],
                })

            data.append({
                "id": str(s.id),
                "name": s.name,
                "created_at": s.created_at,
                "jobs": formatted_jobs,
            })
        return Response(data)

    def post(self, request: Request) -> Response:
        data = self.get_validated_data(ChatSessionSerializer, request.data)
        name = (data.get("name") or "").strip() or "New Chat"
        chat_session = ChatSession.objects.create(user=request.user, name=name)
        return Response({
            "id": str(chat_session.id),
            "name": chat_session.name,
            "created_at": chat_session.created_at,
            "jobs": []
        }, status=status.HTTP_201_CREATED)


class ChatSessionDetailView(SafeAPIExceptionMixin, SerializerValidationMixin, views.APIView):
    """Retrieve, update or delete a specific Chat Session."""
    permission_classes = [IsAuthenticated]

    def _get_chat_session(self, chat_session_id: str, user: Any) -> ChatSession | None:
        """Return the chat session owned by *user*, or None."""
        return ChatSession.objects.filter(id=chat_session_id, user=user).first()

    def patch(self, request: Request, chat_session_id: str) -> Response:
        chat_session = self._get_chat_session(chat_session_id, request.user)
        if chat_session is None:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND)

        data = self.get_validated_data(ChatSessionRenameSerializer, request.data)
        chat_session.name = data["name"].strip()
        chat_session.save(update_fields=['name'])
        return Response({"status": "success", "name": chat_session.name})

    def delete(self, request: Request, chat_session_id: str) -> Response:
        chat_session = self._get_chat_session(chat_session_id, request.user)
        if chat_session is None:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND)

        chat_session.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
