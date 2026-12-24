"""Serializers for the computing module."""
from rest_framework import serializers
from .models import Node, Job


class NodeSerializer(serializers.ModelSerializer):
    """Serializer for GPU Node instances."""

    class Meta:
        """NodeSerializer metadata."""
        model = Node
        fields = '__all__'
        read_only_fields = ('owner', 'last_heartbeat', 'is_active')

class JobSerializer(serializers.ModelSerializer):
    """Serializer for Job instances."""

    class Meta:
        """JobSerializer metadata."""
        model = Job
        fields = '__all__'
        read_only_fields = ('user', 'status', 'result', 'completed_at', 'cost', 'node')


class JobSubmitSerializer(serializers.Serializer):  # pylint: disable=abstract-method
    """Validates incoming job submission payloads."""

    prompt = serializers.CharField(required=True, allow_blank=False)
    model = serializers.CharField(required=True, allow_blank=False)
    stream = serializers.BooleanField(required=True)
    chat_session_id = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class ProviderStatsQuerySerializer(serializers.Serializer):  # pylint: disable=abstract-method
    """Validates query parameters for provider stats."""

    days = serializers.IntegerField(min_value=1, required=False, default=30)


class ChatSessionSerializer(serializers.Serializer):  # pylint: disable=abstract-method
    """Validates chat session creation payload."""

    name = serializers.CharField(
        max_length=255, required=False, default='New Chat', allow_blank=True,
    )


class ChatSessionRenameSerializer(serializers.Serializer):  # pylint: disable=abstract-method
    """Validates chat session rename payload."""

    name = serializers.CharField(max_length=255, required=True, allow_blank=False)
