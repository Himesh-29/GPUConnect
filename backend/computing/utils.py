"""Utility functions for computing module statistics and metrics."""
from __future__ import annotations

import datetime
import functools
import logging
import time
from decimal import Decimal
from typing import Any, Callable, TypeVar

from django.db import DatabaseError
from django.db.models import Count, QuerySet, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from config.config import GlobalConfigService
from payments.models import CreditLog
from .models import Job, Node

logger = logging.getLogger(__name__)
T = TypeVar("T")


def db_retry(
    max_attempts: int | None = 5,
    base_delay: float = 0.1,
    max_delay: float = 60.0,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Retry a callable on DatabaseError with exponential backoff.

    Use max_attempts=None for infinite retries on compensating rollback transactions.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            attempt = 0
            while True:
                try:
                    return func(*args, **kwargs)
                except DatabaseError as exc:
                    attempt += 1
                    if max_attempts is not None and attempt >= max_attempts:
                        raise
                    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                    logger.warning(
                        "DB error in %s (attempt %d): %s; retrying in %.2fs",
                        func.__name__,
                        attempt,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
        return wrapper
    return decorator


def _get_earnings_summary(
    user: Any, since: datetime.datetime
) -> tuple[Decimal, Decimal, list[dict[str, Any]]]:
    """Return total earnings, period earnings, and daily earnings breakdown."""
    earnings_logs = CreditLog.objects.filter(
        user=user,
        amount__gt=0,
        description__startswith="Earned:",
    )
    total_earnings = earnings_logs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    period_earnings = earnings_logs.filter(
        created_at__gte=since,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    earnings_by_day = list(
        earnings_logs.filter(created_at__gte=since)
        .annotate(date=TruncDate("created_at"))
        .values("date")
        .annotate(earned=Sum("amount"), jobs=Count("id"))
        .order_by("date")
    )
    for entry in earnings_by_day:
        entry["date"] = entry["date"].isoformat()
        entry["earned"] = float(entry["earned"])

    return total_earnings, period_earnings, earnings_by_day


def _get_model_breakdown(jobs_served_period: QuerySet[Job]) -> list[dict[str, Any]]:
    """Return per-model job count and provider earnings for served jobs."""
    provider_share = float(GlobalConfigService.get_pricing()["provider_share"])
    model_stats = {}
    for job in jobs_served_period:
        model = "unknown"
        if isinstance(job.input_data, dict):
            model = (job.input_data or {}).get("model", "unknown")
        if model not in model_stats:
            model_stats[model] = {"model": model, "jobs": 0, "earned": 0.0}
        model_stats[model]["jobs"] += 1
        model_stats[model]["earned"] += provider_share
    return list(model_stats.values())


def _get_recent_transactions(user: Any, limit: int = 50) -> list[dict[str, Any]]:
    """Return the user's most recent credit transactions."""
    recent_logs = CreditLog.objects.filter(user=user).order_by("-created_at")[:limit]
    return [{
        "id": log.id,
        "amount": float(log.amount),
        "description": log.description,
        "created_at": log.created_at.isoformat(),
        "type": "earning" if log.amount > 0 else "spending",
    } for log in recent_logs]


def _get_consumer_jobs(user: Any, limit: int = 50) -> tuple[int, list[dict[str, Any]]]:
    """Return total submitted job count and formatted recent consumer jobs."""
    my_jobs = Job.objects.filter(user=user).order_by("-created_at")
    consumer_jobs = []
    for job in my_jobs[:limit]:
        if isinstance(job.input_data, dict):
            raw_prompt = (job.input_data or {}).get("prompt", "")
            prompt = raw_prompt[:80] + ("..." if len(raw_prompt) > 80 else "")
            model = (job.input_data or {}).get("model", "unknown")
        else:
            prompt = str(job.input_data)[:80]
            model = "unknown"
        consumer_jobs.append({
            "id": job.id,
            "status": job.status,
            "prompt": prompt,
            "model": model,
            "cost": str(job.cost),
            "result": job.result,
            "created_at": job.created_at.isoformat(),
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        })
    return my_jobs.count(), consumer_jobs


def get_provider_stats(user: Any, days: int = 30) -> dict[str, Any]:
    """
    Calculates comprehensive provider and consumer metrics for a user.
    Reusable by both REST views and WebSocket consumers.
    """
    since = timezone.now() - datetime.timedelta(days=days)

    my_nodes = Node.objects.filter(owner=user)
    jobs_served = Job.objects.filter(node__owner=user, status="COMPLETED")
    jobs_served_period = jobs_served.filter(completed_at__gte=since)

    total_earnings, period_earnings, earnings_by_day = _get_earnings_summary(user, since)
    total_spent = abs(
        CreditLog.objects.filter(user=user, amount__lt=0)
        .aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    )
    total_consumer_jobs, consumer_jobs = _get_consumer_jobs(user)

    return {
        "provider": {
            "total_earnings": float(total_earnings),
            "period_earnings": float(period_earnings),
            "total_jobs_served": jobs_served.count(),
            "period_jobs_served": jobs_served_period.count(),
            "active_nodes": my_nodes.filter(is_active=True).count(),
            "total_nodes": my_nodes.count(),
            "earnings_by_day": earnings_by_day,
            "model_breakdown": _get_model_breakdown(jobs_served_period),
        },
        "consumer": {
            "total_spent": float(total_spent),
            "total_jobs": total_consumer_jobs,
            "jobs": consumer_jobs,
        },
        "wallet_balance": float(user.wallet_balance),
        "transactions": _get_recent_transactions(user),
        "period_days": days,
    }
