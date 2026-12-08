"""Tests for the popularity engine, with the worked examples of the document."""
import sys
import os
from datetime import datetime, timezone

# Ensure the src package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from recommender.domain.entities import Interaction
from recommender.domain.value_objects import Reaction
from recommender.domain.config import PopularityConfig
from recommender.domain.signals import utc, decay, recency_weight, clamp01
from recommender.domain.engines.popularity import (
    collect_stats, raw_score, min_max, popularity_scores, has_activity,
)


def _get_stats(stats_dict: dict, content_id: str) -> object:
    """Extract PopularityStats from the stats dict for a given content_id."""
    return stats_dict.get(content_id)


def test_collect_stats_basic():
    """Test that collect_stats correctly weights interactions by recency."""
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=timezone.utc)
    interactions = [
        Interaction(
            user_id="u1", content_id="concert-a",
            timestamp=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
            progress_percent=90, reaction=Reaction.LIKE, rating=None,
        ),
    ]
    config = PopularityConfig(popularity_half_life_days=14.0)
    stats_dict = collect_stats(interactions, now, config)
    stats = _get_stats(stats_dict, "concert-a")
    assert stats is not None
    assert stats.weighted_likes > 0


def test_raw_score():
    """Test raw score calculation with views, likes, and dislikes."""
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=timezone.utc)
    interactions = [
        Interaction(
            user_id="u1", content_id="concert-a",
            timestamp=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
            progress_percent=90, reaction=Reaction.LIKE, rating=5),
    ]
    config = PopularityConfig(popularity_half_life_days=14.0)
    stats_dict = collect_stats(interactions, now, config)
    stats = _get_stats(stats_dict, "concert-a")
    rs = raw_score(stats, config)
    assert rs > 0


def test_popularity_scores():
    """Test popularity scores calculation with min-max normalization."""
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=timezone.utc)
    interactions = [
        Interaction(user_id="u1", content_id="concert-a",
                    timestamp=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
                    progress_percent=90, reaction=Reaction.LIKE, rating=5),
        Interaction(user_id="u1", content_id="concert-b",
                    timestamp=datetime(2026, 6, 2, 12, 0, 0, tzinfo=timezone.utc),
                    progress_percent=80, reaction=Reaction.DISLIKE, rating=None),
    ]
    config = PopularityConfig(popularity_half_life_days=14.0)
    stats_dict = collect_stats(interactions, now, config)
    scores = popularity_scores(interactions, ["concert-a", "concert-b"], now, config, stats_dict)
    assert "concert-a" in scores
    assert "concert-b" in scores
    assert 0 <= scores["concert-a"] <= 1
    assert 0 <= scores["concert-b"] <= 1


def test_has_activity():
    """Test that has_activity returns True when there's positive volume."""
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=timezone.utc)
    interactions = [
        Interaction(user_id="u1", content_id="concert-a",
                    timestamp=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
                    progress_percent=90, reaction=Reaction.LIKE, rating=None),
    ]
    config = PopularityConfig(popularity_half_life_days=14.0)
    stats_dict = collect_stats(interactions, now, config)
    stats = _get_stats(stats_dict, "concert-a")
    assert has_activity(stats, config) is True


def test_decay():
    """Test the decay function."""
    # Half-life of 14 days: after 14 days, weight should be 0.5
    w = decay(14.0, 14.0)
    assert abs(w - 0.5) < 0.01, f"Expected 0.5, got {w}"


def test_recency_weight():
    """Test recency_weight function."""
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=timezone.utc)
    old = datetime(2026, 5, 1, 12, 0, 0, tzinfo=timezone.utc)
    w = recency_weight(old, now, 14.0)
    assert 0 < w <= 1


def test_clamp01():
    """Test clamp01 function."""
    assert clamp01(-0.5) == 0.0
    assert clamp01(1.5) == 1.0
    assert clamp01(0.5) == 0.5