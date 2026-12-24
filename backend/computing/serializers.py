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


class JobReadSerializer(serializers.ModelSerializer):
    """Read-only serializer formatting Job fields for detail and list views."""

    chat_session_id = serializers.SerializerMethodField()
    prompt = serializers.SerializerMethodField()
    model = serializers.SerializerMethodField()
    cost = serializers.SerializerMethodField()

    class Meta:
        """JobReadSerializer metadata."""
        model = Job
        fields = (
            'id', 'chat_session_id', 'status', 'result',
            'prompt', 'model', 'cost', 'created_at', 'completed_at',
        )

    def get_chat_session_id(self, obj):
        """Return chat session ID as string or None."""
        return str(obj.session_id) if obj.session_id is not None else None

    def get_prompt(self, obj):
        """Return prompt from input_data."""
        return obj.input_data.get("prompt", "") if isinstance(obj.input_data, dict) else ""

    def get_model(self, obj):
        """Return model name from input_data."""
        return obj.input_data.get("model", "") if isinstance(obj.input_data, dict) else ""

    def get_cost(self, obj):
        """Return cost as string or None."""
        return str(obj.cost) if obj.cost else None