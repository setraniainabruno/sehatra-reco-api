"""Value objects for the popularity engine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from recommender.domain.exceptions import InvalidConfiguration


class Reaction(str, Enum):
    """Explicit user reactions."""

    LIKE = "like"
    DISLIKE = "dislike"


@dataclass(frozen=True)
class EngineWeights:
    """Weights for the engines (only popularity field is used)."""

    content_based: float = 0.0
    collaborative: float = 0.0
    popularity: float = 0.0
    freshness: float = 0.0

    def __post_init__(self) -> None:
        for engine in ("content_based", "collaborative", "popularity", "freshness"):
            value = getattr(self, engine)
            if not (isinstance(value, (int, float)) and value >= 0):
                raise InvalidConfiguration(
                    f"Weight of {engine} must be >= 0, got {value!r}."
                )

    def get(self, engine: str) -> float:
        return getattr(self, engine)