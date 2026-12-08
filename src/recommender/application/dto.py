"""Data Transfer Objects for the popularity-focused API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Mapping

from recommender.domain.entities import Content, Interaction


@dataclass(frozen=True)
class TrendingRequest:
    """Request body for the trending/popularity endpoint."""
    user: dict = field(default_factory=dict)
    catalog: tuple[Content, ...] = field(default_factory=tuple)
    interactions: tuple[Interaction, ...] = field(default_factory=tuple)
    impressions: tuple = field(default_factory=dict)
    filters: dict = field(default_factory=dict)
    options: dict = field(default_factory=dict)
    window_days: int | None = None
    now: datetime | None = None
    config_overrides: Mapping[str, object] = field(default_factory=dict)