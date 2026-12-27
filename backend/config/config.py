"""Centralized DB-backed global configuration with retry and fallback."""
from __future__ import annotations

import logging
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
    """Provides scoped access to DB-backed global configuration sections."""

    @classmethod
    def __get_config(
        cls, max_attempts: int = 5, base_delay: float = 0.1
    ) -> dict[str, dict[str, Any]]:
        """Fetch full global config from DB with exponential retry and fallback."""
        from computing.models import GlobalConfig  # pylint: disable=import-outside-toplevel

        for attempt in range(max_attempts):
            try:
                config = GlobalConfig.objects.get(pk=1)
                return {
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
            except GlobalConfig.DoesNotExist:
                logger.warning("GlobalConfig(pk=1) not found; using default global config.")
                return {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}
            except DatabaseError as exc:
                if attempt == max_attempts - 1:
                    logger.warning(
                        "Database unavailable after %d attempts (%s); using default global config.",
                        max_attempts,
                        exc,
                    )
                    return {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}
                time.sleep(base_delay * (2 ** attempt))
        return {k: dict(v) for k, v in DEFAULT_GLOBAL_CONFIG.items()}

    @classmethod
    def get_pricing(cls) -> dict[str, Decimal]:
        """Return only the pricing configuration section."""
        return cls.__get_config()["pricing"]

    @classmethod
    def get_node_heartbeat(cls) -> dict[str, int]:
        """Return only the node heartbeat configuration section."""
        return cls.__get_config()["node_heartbeat"]
