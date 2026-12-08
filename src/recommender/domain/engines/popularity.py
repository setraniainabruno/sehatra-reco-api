"""Popularity-based filtering: "ce que tout le monde regarde" (slide 5).

Each event is weighted by 2 ** (-age / half_life). Views and likes (and dislikes,
negatively) are summed; ratings use a Bayesian average so that a single vote
cannot give a perfect score. The volume goes through log then min-max so it can
be combined with the other engines.
"""
from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import datetime

from recommender.domain.config import PopularityConfig
from recommender.domain.entities import Interaction
from recommender.domain.signals import clamp01, recency_weight
from recommender.domain.value_objects import Reaction


@dataclass
class PopularityStats:
    weighted_views: float = 0.0
    weighted_likes: float = 0.0
    weighted_dislikes: float = 0.0
    rating_sum: float = 0.0
    rating_count: int = 0


def collect_stats(
    interactions: Iterable[Interaction], now: datetime, config: PopularityConfig
) -> dict[str, PopularityStats]:
    stats: dict[str, PopularityStats] = defaultdict(PopularityStats)
    for i in interactions:
        weight = recency_weight(i.timestamp, now, config.popularity_half_life_days)
        entry = stats[i.content_id]
        if i.progress_percent is not None and i.progress_percent >= config.view_min_progress:
            entry.weighted_views += weight
        if i.reaction is Reaction.LIKE:
            entry.weighted_likes += weight
        elif i.reaction is Reaction.DISLIKE:
            entry.weighted_dislikes += weight
        if i.rating is not None:
            entry.rating_sum += i.rating
            entry.rating_count += 1
    return dict(stats)


def raw_score(stats: PopularityStats | None, config: PopularityConfig) -> float:
    if stats is None:
        return 0.0
    value = (
        stats.weighted_views
        + config.like_weight * stats.weighted_likes
        - config.dislike_weight * stats.weighted_dislikes
    )
    return max(0.0, value)


def min_max(values: dict[str, float]) -> dict[str, float]:
    if not values:
        return {}
    low, high = min(values.values()), max(values.values())
    if high == low:
        return {k: 0.0 for k in values}
    return {k: (v - low) / (high - low) for k, v in values.items()}


def popularity_scores(
    interactions: Iterable[Interaction],
    candidate_ids: Collection[str],
    now: datetime,
    config: PopularityConfig,
    stats: dict[str, PopularityStats] | None = None,
) -> dict[str, float]:
    """Popularity of each candidate, normalized to [0, 1] (min-max makes the least
    popular candidate 0: use `has_activity` to know whether there was any activity)."""
    if stats is None:
        stats = collect_stats(interactions, now, config)
    volume = min_max({cid: math.log1p(raw_score(stats.get(cid), config)) for cid in candidate_ids})

    rated = [stats[cid] for cid in candidate_ids if cid in stats and stats[cid].rating_count]
    if not rated or config.rating_share == 0:
        return volume

    total_votes = sum(s.rating_count for s in rated)
    global_mean = sum(s.rating_sum for s in rated) / total_votes
    scores: dict[str, float] = {}
    for cid in candidate_ids:
        s = stats.get(cid)
        votes = s.rating_count if s else 0
        total = s.rating_sum if s else 0.0
        bayes = (config.rating_prior_count * global_mean + total) / (config.rating_prior_count + votes)
        rating_norm = clamp01((bayes - 1.0) / 4.0)
        scores[cid] = (1 - config.rating_share) * volume[cid] + config.rating_share * rating_norm
    return scores


def has_activity(stats: PopularityStats | None, config: PopularityConfig) -> bool:
    """True if the content has a positive popularity volume (a trending content needs activity)."""
    return raw_score(stats, config) > 0