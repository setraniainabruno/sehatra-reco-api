"""Tunable parameters for the popularity engine."""

from __future__ import annotations

from dataclasses import dataclass, field

from recommender.domain.exceptions import InvalidConfiguration
from recommender.domain.value_objects import Reaction, EngineWeights


@dataclass(frozen=True)
class PopularityConfig:
    """Configuration for the popularity engine."""

    # --- popularity (slide 5) ----------------------------------------------
    popularity_half_life_days: float = 14.0  # weight = 2 ** (-age / half_life)
    like_weight: float = 3.0
    dislike_weight: float = 3.0
    view_min_progress: float = 5.0  # % watched for a play to count as a view
    rating_prior_count: float = 5.0  # Bayesian average: one vote cannot give a perfect score
    rating_share: float = 0.25  # share of the rating in the popularity score

    def __post_init__(self) -> None:
        if self.popularity_half_life_days <= 0:
            raise InvalidConfiguration("popularity_half_life_days must be > 0.")
        if not 0 <= self.rating_share <= 1:
            raise InvalidConfiguration("rating_share must be between 0 and 1.")
        if not 0 <= self.view_min_progress <= 100:
            raise InvalidConfiguration("view_min_progress must be between 0 and 100.")