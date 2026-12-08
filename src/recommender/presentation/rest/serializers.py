"""Input validation for the popularity-focused REST adapter.

The caller sends all the data the service needs (no database).
"""

from rest_framework import serializers

ACCESS = ["free", "premium"]
REACTIONS = ["like", "dislike"]


def _strings(**kwargs):
    return serializers.ListField(
        child=serializers.CharField(allow_blank=False), required=False, default=list, **kwargs
    )


class ContentSerializer(serializers.Serializer):
    """Serializer for Content objects."""
    id = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField(required=False, allow_blank=True, default="")
    language = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    type = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    genres = _strings()
    artists = _strings()
    duration_seconds = serializers.FloatField(required=False, allow_null=True, min_value=0, default=None)
    access = serializers.ChoiceField(choices=["free", "premium"], default="free")
    is_available = serializers.BooleanField(default=True)


class TrendingRequestSerializer(serializers.Serializer):
    """Request body for the trending/popularity endpoint."""

    user = serializers.DictField(required=False, default=dict)
    catalog = serializers.ListField(
        child=ContentSerializer(), allow_empty=False
    )
    interactions = serializers.ListField(
        child=serializers.DictField(), required=False, default=list
    )
    impressions = serializers.ListField(
        child=serializers.DictField(), required=False, default=list
    )
    filters = serializers.DictField(required=False, default=dict)
    options = serializers.DictField(required=False, default=dict)
    window_days = serializers.IntegerField(required=False, min_value=1, max_value=3650)


class EngineStatusSerializer(serializers.Serializer):
    active = serializers.BooleanField(help_text="Whether the engine contributed to the ranking.")
    weight = serializers.FloatField(help_text="Weight used in the fusion (0 when inactive).")
    reason = serializers.CharField(
        allow_null=True,
        help_text="Why the engine is inactive: `not_enough_data_volume` or `weight_is_zero`. Null when active.",
    )


class ReasonSerializer(serializers.Serializer):
    engine = serializers.CharField(help_text="Engine that explains the recommendation.")
    value = serializers.FloatField(help_text="Strength of the reason.")


class RecommendedItemSerializer(serializers.Serializer):
    rank = serializers.IntegerField(help_text="Position in the list, starting at 1.")
    content_id = serializers.CharField()
    title = serializers.CharField()
    score = serializers.FloatField(help_text="Final popularity score.")
    components = serializers.DictField(
        child=serializers.FloatField(), help_text="Score of each active engine, between 0 and 1."
    )
    reasons = ReasonSerializer(many=True)


class RecommendationResponseSerializer(serializers.Serializer):
    list = serializers.ChoiceField(choices=["trending"])
    stage = serializers.ChoiceField(
        choices=["cold_start", "early", "established"], allow_null=True,
        help_text="User stage (for trending only: null)."
    )
    generated_at = serializers.DateTimeField()
    candidate_count = serializers.IntegerField(
        help_text="Contents considered before the limit is applied."
    )
    engines = serializers.DictField(
        child=EngineStatusSerializer(),
        help_text="Status of `popularity` engine.")
    warnings = serializers.ListField(child=serializers.CharField())
    items = RecommendedItemSerializer(many=True)


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField(default="ok")


class ErrorSerializer(serializers.Serializer):
    """Generic error response serializer."""
    non_field_errors = serializers.ListField(child=serializers.CharField(), default=[])


class OptionsSerializer(serializers.Serializer):
    """Everything is optional: defaults come from the design document / environment."""

    limit = serializers.IntegerField(min_value=1, max_value=100, default=20)
    now = serializers.DateTimeField(required=False, help_text="Reference time (default: server time).")
    window_days = serializers.IntegerField(required=False, min_value=1, max_value=3650,
                                           help_text="Trending only: ignore interactions older than N days.")
    mmr_lambda = serializers.FloatField(required=False, min_value=0, max_value=1)
    max_per_artist = serializers.IntegerField(required=False, min_value=0)
    seen_progress_threshold = serializers.FloatField(required=False, min_value=0, max_value=100)
    premium_policy = serializers.ChoiceField(choices=["show", "hide"], required=False)