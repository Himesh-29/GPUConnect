"""Centralized DB-backed global configuration with retry and fallback."""
from __future__ import annotations

import logging
import threading
import time
from decimal import Decimal
from typing import Any

from django.db import DatabaseError

logger = logging.getLogger(__name__)

DEFAULT_GLOBAL_CONFIG: dict[str, dict[str, Any]] = {
    "pricing": {
        "base_job_cost": Decimal("1.00"),
        "stream_surcharge": Decimal("0.05"),
        "provider_share": Decimal("1.00"),
    },
    "node_heartbeat": {
        "keep_alive_interval": 15,
        "node_stale_threshold_seconds": 45,
    },
}


class GlobalConfigService:
    """Provides scoped, 5-minute TTL cached access to DB-backed global configuration."""

    _TTL_SECONDS: float = 300.0
    _lock = threading.Lock()
    _cached_config: dict[str, dict[str, Any]] | None = None
    _cache_expires_at: float = 0.0

    @classmethod
    def clear_cache(cls) -> None:
        """Invalidate the in-memory global config cache."""
        with cls._lock:
            cls._cached_config = None
            cls._cache_expires_at = 0.0

    @classmethod
    def __get_config(
        cls, max_attempts: int = 5, base_delay: float = 0.1
    ) -> dict[str, dict[str, Any]]:
        """Fetch full global config from cache or DB with exponential retry and fallback."""
        now = time.monotonic()
        with cls._lock:
            if cls._cached_config is not None and now < cls._cache_expires_at:
                return cls._cached_config

        from computing.models import GlobalConfig  # pylint: disable=import-outside-toplevel

        result: dict[str, dict[str, Any]] | None = None
        for attempt in range(max_attempts):
            try:
                config = GlobalConfig.objects.get(pk=1)
                result = {
                    "pricing": {
                        "base_job_cost": config.base_job_cost,
                        "stream_surcharge": config.stream_surcharge,
                        "provider_share": config.provider_share,
                    },
                    "node_heartbeat": {
                        "keep_alive_interval": config.keep_alive_interval,
                        "node_stale_threshold_seconds": config.node_stale_threshold_seconds,
                    },
                }
                break
            except GlobalConfig.DoesNotExist:
                logger.warning("GlobalConfig(pk=1) not found; using default global config.")
                result = {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}
                break
            except DatabaseError as exc:
                if attempt == max_attempts - 1:
                    logger.warning(
                        "Database unavailable after %d attempts (%s); using default global config.",
                        max_attempts,
                        exc,
                    )
                    result = {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}
                    break
                time.sleep(base_delay * (2 ** attempt))

        if result is None:
            result = {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}

        with cls._lock:
            cls._cached_config = result
            cls._cache_expires_at = time.monotonic() + cls._TTL_SECONDS
        return result

    @classmethod
    def get_pricing(cls) -> dict[str, Decimal]:
        """Return only the pricing configuration section."""
        return cls.__get_config()["pricing"]

    @classmethod
    def get_node_heartbeat(cls) -> dict[str, int]:
        """Return only the node heartbeat configuration section."""
        return cls.__get_config()["node_heartbeat"]
