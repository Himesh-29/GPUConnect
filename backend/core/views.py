"""Views for the core module — registration, profiles, and agent tokens."""
from __future__ import annotations

import logging
from typing import Any

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection
from django.utils import timezone
from rest_framework import generics, permissions, views, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .mixins import SerializerValidationMixin
from .models import AgentToken
from .serializers import (
    AgentTokenGenerateSerializer,
    RegisterSerializer,
    UserSerializer,
)

logger = logging.getLogger(__name__)
User = get_user_model()


class SafeAPIExceptionMixin:
    """Handle unexpected DatabaseError and unhandled exceptions cleanly as JSON 500."""

    def handle_exception(self, exc: Exception) -> Response:
        if isinstance(exc, DatabaseError):
            logger.exception("Database error in %s", self.__class__.__name__)
            return Response(
                {"error": "A database error occurred. Please try again later."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return super().handle_exception(exc)  # type: ignore[misc]

class RegisterView(generics.CreateAPIView):
    """Register a new user account."""
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Allow username/password registration only in local DEBUG mode."""
        if settings.DEBUG:
            return super().post(request, *args, **kwargs)
        return Response(
            {
                "error": (
                    "Username/password registration is temporarily disabled. "
                    "Please sign up with Google or GitHub."
                )
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class DisabledTokenObtainPairView(TokenObtainPairView):
    """Allow username/password JWT login only in local DEBUG mode."""
    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Allow username/password login only in local DEBUG mode."""
        if settings.DEBUG:
            return super().post(request, *args, **kwargs)
        return Response(
            {
                "error": (
                    "Username/password login is temporarily disabled. "
                    "Please sign in with Google or GitHub."
                )
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

class UserProfileView(SafeAPIExceptionMixin, generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile."""
    queryset = User.objects.all()
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserSerializer

    def get_object(self) -> Any:
        """Return the current authenticated user."""
        return self.request.user


class AgentTokenGenerateView(SafeAPIExceptionMixin, SerializerValidationMixin, views.APIView):
    """Generate a new agent token. Returns the raw token ONCE."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request) -> Response:
        """Generate a new agent token; returns the raw token once."""
        data = self.get_validated_data(AgentTokenGenerateSerializer, request.data)
        label = data.get('label') or 'Default Agent'

        # Limit to 10 active tokens per user
        active_count = AgentToken.objects.filter(user=request.user, is_active=True).count()
        if active_count >= 10:
            return Response(
                {"error": "Maximum 10 active tokens allowed. Revoke an existing token first."},
                status=status.HTTP_400_BAD_REQUEST
            )

        agent_token, raw_token = AgentToken.generate(user=request.user, label=label)
        return Response({
            "token": raw_token,
            "id": agent_token.id,
            "label": agent_token.label,
            "created_at": agent_token.created_at.isoformat(),
            "message": "Save this token — it will NOT be shown again."
        }, status=status.HTTP_201_CREATED)


class AgentTokenListView(SafeAPIExceptionMixin, views.APIView):
    """List all active agent tokens for the current user."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        """List all active agent tokens for the current user."""
        tokens = AgentToken.objects.filter(user=request.user, is_active=True)
        data = [{
            "id": t.id,
            "label": t.label,
            "created_at": t.created_at.isoformat(),
            "last_used": t.last_used.isoformat() if t.last_used else None,
            "token_prefix": f"gpc_{t.token_hash[:8]}...",
        } for t in tokens]
        return Response(data)


class AgentTokenRevokeView(SafeAPIExceptionMixin, views.APIView):
    """Revoke an agent token by ID."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request, token_id: int) -> Response:
        """Revoke an agent token by ID."""
        try:
            token = AgentToken.objects.get(id=token_id, user=request.user, is_active=True)
            token.is_active = False
            token.save()
            return Response({"status": "revoked", "id": token_id})
        except AgentToken.DoesNotExist:
            return Response(
                {"error": "Token not found or already revoked."},
                status=status.HTTP_404_NOT_FOUND
            )


class HealthCheckView(views.APIView):
    """Health check endpoint for cron jobs and monitoring. No auth required."""
    permission_classes = [permissions.AllowAny]

    def get(self, _request: Request) -> Response:
        """Return service health status including database and Redis checks."""
        db_status = "up"
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:  # pylint: disable=broad-exception-caught
            db_status = "down"

        redis_status = "up"
        try:
            channel_layer = get_channel_layer()
            if channel_layer is None:
                redis_status = "down"
            else:
                async_to_sync(channel_layer.group_discard)(
                    "health_check_probe", "probe"
                )
        except Exception:  # pylint: disable=broad-exception-caught
            redis_status = "down"

        overall_healthy = db_status == "up" and redis_status == "up"
        return Response(
            {
                "status": "healthy" if overall_healthy else "degraded",
                "service": "GPU Connect API",
                "timestamp": timezone.now().isoformat(),
                "version": "2.1",
                "dependencies": {
                    "database": db_status,
                    "redis": redis_status,
                },
            },
            status=status.HTTP_200_OK if overall_healthy else status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
