"""Composition root: the only place that knows the concrete classes.

REST views ask it for ready-made use cases and never build encoders themselves.
"""

from __future__ import annotations

from django.conf import settings

from recommender.application.use_cases import GetTrending
from recommender.domain.config import PopularityConfig
from recommender.domain.signals import utc


class SystemClock:
    """Simple clock implementing the Clock protocol."""
    def now(self):
        import datetime
        return datetime.datetime.now(datetime.timezone.utc)


def build_config() -> PopularityConfig:
    """Default tunables (document values) overridden by environment settings."""
    values = dict(settings.RECOMMENDER)
    return PopularityConfig(**values)


def build_get_trending() -> GetTrending:
    """Build the GetTrending use case for popularity calculation."""
    return GetTrending(SystemClock(), build_config())