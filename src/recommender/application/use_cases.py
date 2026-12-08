"""The use cases of the service, focused on popularity calculation.

Each use case is stateless: data comes with the request.
"""

from __future__ import annotations

from collections import defaultdict, Counter
from collections.abc import Mapping, Sequence
from dataclasses import fields, replace
from datetime import datetime, timedelta

from recommender.application.dto import TrendingRequest
from recommender.domain.config import PopularityConfig
from recommender.domain.engines.popularity import (
    collect_stats,
    has_activity,
    popularity_scores,
)
from recommender.domain.entities import Content, Interaction
from recommender.domain.exceptions import InvalidConfiguration
from recommender.domain.signals import effective_progress, utc
from recommender.domain.value_objects import EngineWeights


_CONFIG_FIELDS = {f.name for f in fields(PopularityConfig)}


# ---------------------------------------------------------------- helpers ---
def apply_overrides(config: PopularityConfig, overrides: Mapping[str, object]) -> PopularityConfig:
    unknown = set(overrides) - _CONFIG_FIELDS
    if unknown:
        raise InvalidConfiguration(f"Unknown option(s): {', '.join(sorted(unknown))}.")
    return replace(config, **overrides) if overrides else config


def normalize_interactions(
    interactions: Sequence[Interaction], catalog: Mapping[str, Content]
) -> list[Interaction]:
    """Fill `progress_percent` from `watched_seconds` and the content duration."""
    result = []
    for interaction in interactions:
        if interaction.progress_percent is None and interaction.watched_seconds is not None:
            content = catalog.get(interaction.content_id)
            progress = effective_progress(interaction, content.duration_seconds if content else None)
            if progress is not None:
                interaction = replace(interaction, progress_percent=progress)
        result.append(interaction)
    return result


def _build_response(
    *,
    list_name: str,
    stage,
    selected,
    reasons_by_id,
    catalog,
    engines,
    warnings,
    candidate_count: int,
    now: datetime,
) -> dict:
    """Build the recommendation response dict.
    
    `selected` is a list of Content objects.
    """
    engines_dict = {}
    for name, engine_info in engines.items():
        engines_dict[name] = {
            "active": engine_info["active"] if isinstance(engine_info, dict) else engine_info.active,
            "weight": engine_info["weight"] if isinstance(engine_info, dict) else engine_info.weight,
            "reason": engine_info["reason"] if isinstance(engine_info, dict) else engine_info.reason,
        }
    
    items = []
    for rank, content in enumerate(selected, start=1):
        reason_info = reasons_by_id.get(content.id, {})
        if isinstance(reason_info, dict):
            score = float(reason_info.get("value", 0.0))
        else:
            score = 0.0
        components = {"popularity": score}
        items.append({
            "rank": rank,
            "content_id": content.id,
            "title": content.title,
            "score": score,
            "components": components,
            "reasons": [
                {"engine": "popularity", "value": round(score, 4)}
            ],
        })
    return {
        "list": list_name,
        "generated_at": now.isoformat() if now else None,
        "candidate_count": candidate_count,
        "engines": engines_dict,
        "warnings": list(warnings),
        "items": items,
    }


def _engine_statuses(weights: EngineWeights, active: set[str]) -> dict[str, dict]:
    """Return engine statuses for the response."""
    applied = {e: weights.get(e) for e in ("popularity",) if e in active}
    return {
        "popularity": {
            "active": "popularity" in active,
            "weight": applied.get("popularity", 0.0),
            "reason": None,
        }
    }


# -------------------------------------------------------------- use cases ---

class GetTrending:
    """"Tendances / Popularity": popularity only (works from day one, no personalization)."""

    def __init__(self, clock, config: PopularityConfig) -> None:
        self._clock, self._config = clock, config

    def execute(self, request: TrendingRequest) -> dict:
        config = apply_overrides(self._config, request.config_overrides)
        now = utc(request.now or self._clock.now())
        catalog = {c.id: c for c in request.catalog}
        interactions = normalize_interactions(request.interactions, catalog)

        # Filter by window if specified
        if request.window_days:
            since = now - timedelta(days=request.window_days)
            interactions = [i for i in interactions if utc(i.timestamp) >= since]

        # Collect popularity stats
        stats = collect_stats(interactions, now, config)

        # Filter candidates to those with activity
        candidates = [c for c in request.catalog if has_activity(stats.get(c.id), config)]
        candidate_ids = [c.id for c in candidates]

        if not candidate_ids:
            weights = EngineWeights(popularity=1.0)
            return _build_response(
                list_name="trending", stage=None, selected=[],
                reasons_by_id={}, catalog=catalog,
                engines=_engine_statuses(weights, {"popularity"}),
                warnings=["No content has any interaction in the selected period."],
                candidate_count=0, now=now,
            )

        # Calculate popularity scores
        popularity = popularity_scores(interactions, candidate_ids, now, config, stats)

        # Build components dict
        components = {"popularity": popularity}

        weights = EngineWeights(popularity=1.0)
        fused = {cid: popularity.get(cid, 0.0) for cid in candidate_ids}

        # Apply fatigue if there are impressions (simplified)
        shown = Counter()
        clicked = set()
        for imp in request.impressions:
            if imp.get("user_id") != request.user.get("id", ""):
                continue
            shown[imp.get("content_id")] += 1
            if imp.get("clicked"):
                clicked.add(imp.get("content_id"))

        for content_id, count in shown.items():
            if content_id in clicked or count < 3:
                continue
            excess = count - 3 + 1
            multiplier = max(0.2, 0.7 ** excess)
            for cid in candidate_ids:
                if cid == content_id and content_id in fused:
                    fused[cid] *= multiplier

        # Rank by score descending
        ranked = sorted(candidates, key=lambda c: fused.get(c.id, 0.0), reverse=True)

        # Limit by request.options.limit
        limit = request.options.get("limit", 20) if request.options else 20
        selected = ranked[:limit]

        reasons = {
            c.id: {"engine": "popularity", "value": round(fused.get(c.id, 0.0), 4)}
            for c in selected
        }
        warnings = []

        return _build_response(
            list_name="trending", stage=None, selected=selected,
            reasons_by_id=reasons, catalog=catalog,
            engines=_engine_statuses(weights, {"popularity"}),
            warnings=warnings, candidate_count=len(candidates), now=now,
        )