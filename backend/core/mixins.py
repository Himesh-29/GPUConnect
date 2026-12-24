"""Shared view mixins for DRF API views."""


class SerializerValidationMixin:
    """Validate request payloads with a DRF serializer, returning HTTP 400 on error."""

    def get_validated_data(self, serializer_class, data):
        """Return validated_data or raise DRF ValidationError (HTTP 400)."""
        serializer = serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data
