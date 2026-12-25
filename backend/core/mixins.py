"""Shared view mixins for DRF API views."""
from __future__ import annotations

from typing import Any

from rest_framework.serializers import BaseSerializer


class SerializerValidationMixin:
    """Validate request payloads with a DRF serializer, returning HTTP 400 on error."""

    def get_validated_data(
        self, serializer_class: type[BaseSerializer[Any]], data: Any
    ) -> dict[str, Any]:
        """Return validated_data or raise DRF ValidationError (HTTP 400)."""
        serializer = serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data
