"""Shared view mixins for DRF API views."""
from __future__ import annotations

import logging
from typing import Any

from django.db import DatabaseError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

logger = logging.getLogger(__name__)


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


class SerializerValidationMixin:
    """Validate request payloads with a DRF serializer, returning HTTP 400 on error."""

    def get_validated_data(
        self, serializer_class: type[BaseSerializer[Any]], data: Any
    ) -> dict[str, Any]:
        """Return validated_data or raise DRF ValidationError (HTTP 400)."""
        serializer = serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data
