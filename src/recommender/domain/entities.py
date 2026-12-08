"""Domain entities for the popularity engine."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

from recommender.domain.value_objects import Reaction


@dataclass(frozen=True)
class Interaction:
    """A user-content interaction, as sent with each request."""
    user_id: str
    content_id: str
    timestamp: datetime
    progress_percent: float | None = None  # 0..100, optional
    watched_seconds: float | None = None  # alternative to progress, normalized with duration
    reaction: Reaction | None = None
    rating: float | None = None  # 1..5, optional


@dataclass(frozen=True)
class Content:
    """A content item, as described by the main backend."""
    id: str
    title: str
    description: str = ""
    language: str | None = None
    type: str | None = None
    genres: tuple[str, ...] = ()
    artists: tuple[str, ...] = ()
    duration_seconds: float | None = None
    published_at: datetime | None = None
    access: str = "free"
    is_available: bool = True