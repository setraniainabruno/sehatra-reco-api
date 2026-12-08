"""Utility functions for signal processing: recency, decay, clamping."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone


def utc(moment: datetime) -> datetime:
    """Aware UTC datetime (naive datetimes are assumed to be UTC)."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def clamp01(value: float) -> float:
    return min(1.0, max(0.0, value))


def age_days(moment: datetime, now: datetime) -> float:
    return max(0.0, (utc(now) - utc(moment)).total_seconds() / 86400.0)


def decay(age_in_days: float, half_life_days: float) -> float:
    """Weight = 2 ** (-age / half_life): an event loses half its weight every half-life."""
    return 0.5 ** (max(0.0, age_in_days) / half_life_days)


def recency_weight(moment: datetime, now: datetime, half_life_days: float) -> float:
    return decay(age_days(moment, now), half_life_days)


def effective_progress(interaction, duration_seconds: float | None) -> float | None:
    """Watch progress in %, using the content duration when only seconds were sent."""
    if interaction.progress_percent is not None:
        return min(100.0, max(0.0, interaction.progress_percent))
    if interaction.watched_seconds is not None and duration_seconds and duration_seconds > 0:
        return min(100.0, max(0.0, interaction.watched_seconds / duration_seconds * 100.0))
    return None