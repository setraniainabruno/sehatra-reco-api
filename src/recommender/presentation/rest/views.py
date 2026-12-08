"""REST adapter. Views validate input, call a use case and format the output.

No business logic here. Only popularity-focused endpoints.
"""
from datetime import datetime, timezone
from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema
from recommender.presentation.rest.openapi import TRENDING, HEALTH
from container import build_get_trending
from recommender.application.dto import TrendingRequest
from recommender.domain.entities import Content, Interaction
from recommender.domain.value_objects import Reaction
from recommender.presentation.rest.serializers import TrendingRequestSerializer


def _content_from_dict(d: dict) -> Content:
    """Convert a dict to a Content dataclass instance."""
    return Content(
        id=d["id"],
        title=d["title"],
        description=d.get("description", ""),
        language=d.get("language"),
        type=d.get("type"),
        genres=tuple(d.get("genres", [])),
        artists=tuple(d.get("artists", [])),
        duration_seconds=d.get("duration_seconds"),
        access=d.get("access", "free"),
        is_available=d.get("is_available", True),
    )


def _interaction_from_dict(d: dict) -> Interaction:
    """Convert a dict to an Interaction dataclass instance."""
    # Parse timestamp - handle both ISO format strings and datetime objects
    ts = d.get("timestamp", "")
    if isinstance(ts, str):
        # Try parsing ISO format string
        try:
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            ts = datetime.now(timezone.utc)
    elif not isinstance(ts, datetime):
        ts = datetime.now(timezone.utc)
    
    return Interaction(
        user_id=d["user_id"],
        content_id=d["content_id"],
        timestamp=ts,
        progress_percent=d.get("progress_percent"),
        watched_seconds=d.get("watched_seconds"),
        reaction=Reaction(d["reaction"]) if d.get("reaction") else None,
        rating=d.get("rating"),
    )


@TRENDING
class TrendingView(APIView):
    """POST /api/v1/recommendations/trending/  ("Tendances" / Popularity)

    Calculates popularity scores for contents based on weighted views, likes, dislikes,
    and ratings with Bayesian averaging. Works from day one without personalization.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        # Use DRF's data if available, otherwise fall back to body parsing
        data = getattr(request, 'data', None)
        if data is None:
            # Try to parse the body as JSON
            import json
            try:
                data = json.loads(request.body)
            except (json.JSONDecodeError, AttributeError):
                data = {}

        too_large = self._check_sizes(data)
        if too_large:
            return Response({"detail": too_large}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        serializer = TrendingRequestSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        
        # Convert validated data to Content and Interaction objects
        catalog_data = serializer.validated_data.get("catalog", [])
        contents = [_content_from_dict(d) for d in catalog_data]
        
        interactions_data = serializer.validated_data.get("interactions", [])
        interactions = [_interaction_from_dict(d) for d in interactions_data]
        
        # Create TrendingRequest with proper objects
        tr_request = TrendingRequest(
            user=serializer.validated_data.get("user", {}),
            catalog=tuple(contents),
            interactions=tuple(interactions),
            config_overrides=serializer.validated_data.get("config_overrides", {}),
            impressions=tuple(serializer.validated_data.get("impressions", [])),
            options=serializer.validated_data.get("options", {}),
            window_days=serializer.validated_data.get("window_days"),
        )
        
        try:
            result = build_get_trending().execute(tr_request)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)

    @staticmethod
    def _check_sizes(payload) -> str | None:
        """Cheap guard run before the (costly) validation of a huge payload."""
        if not isinstance(payload, dict):
            return None
        limits = {
            "catalog": settings.RECOMMENDER_MAX_CATALOG,
            "interactions": settings.RECOMMENDER_MAX_INTERACTIONS,
            "impressions": settings.RECOMMENDER_MAX_INTERACTIONS,
        }
        for name, limit in limits.items():
            value = payload.get(name)
            if isinstance(value, list) and len(value) > limit:
                return f"`{name}` has {len(value)} items; the maximum is {limit}."
        return None


@HEALTH
class HealthView(APIView):
    """GET /health/  (no authentication: for orchestrators and load balancers)"""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})