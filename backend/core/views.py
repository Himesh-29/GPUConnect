"""Views for the core module — registration, profiles, and agent tokens."""
import logging

from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.utils import timezone
from rest_framework import generics, permissions, views, status
from rest_framework.response import Response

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
    """Catch unexpected server/DB errors in DRF views and return JSON 500."""

    def handle_exception(self, exc):
        """Delegate known exceptions to DRF; return JSON 500 on unexpected errors."""
        try:
            return super().handle_exception(exc)
        except DatabaseError:
            logger.exception("Database error in %s", self.__class__.__name__)
            return Response(
                {"error": "A database error occurred. Please try again later."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception:
            logger.exception("Unhandled error in %s", self.__class__.__name__)
            return Response(
                {"error": "An unexpected error occurred."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class RegisterView(SafeAPIExceptionMixin, generics.CreateAPIView):
    """Register a new user account."""
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = RegisterSerializer


class UserProfileView(SafeAPIExceptionMixin, generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile."""
    queryset = User.objects.all()
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserSerializer

    def get_object(self):
        """Return the current authenticated user."""
        return self.request.user


class AgentTokenGenerateView(SafeAPIExceptionMixin, SerializerValidationMixin, views.APIView):
    """Generate a new agent token. Returns the raw token ONCE."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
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

    def get(self, request):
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

    def post(self, request, token_id):
        """Revoke an agent token by ID."""
        try:
            token = AgentToken.objects.get(id=token_id, user=request.user, is_active=True)
            token.is_active = False
            token.save(update_fields=['is_active'])
            return Response({"status": "revoked", "id": token_id})
        except AgentToken.DoesNotExist:
            return Response(
                {"error": "Token not found or already revoked."},
                status=status.HTTP_404_NOT_FOUND
            )


class HealthCheckView(SafeAPIExceptionMixin, views.APIView):
    """Health check endpoint for cron jobs and monitoring. No auth required."""
    permission_classes = [permissions.AllowAny]

    def get(self, _request):
        """Return service health status."""
        return Response({
            "status": "healthy",
            "service": "GPU Connect API",
            "timestamp": timezone.now().isoformat(),
            "version": "2.1"
        })
