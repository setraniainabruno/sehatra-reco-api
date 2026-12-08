"""OpenAPI (Swagger) documentation of the REST adapter.

Only describes the contract: no behaviour lives here. The request examples are the real payloads
shipped in `examples/`, so the documentation and the tests share the same files.
"""
import json
from pathlib import Path

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema

from recommender.presentation.rest import serializers


class ApiKeyAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "recommender.presentation.rest.authentication.ApiKeyAuthentication"
    name = "ApiKeyAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "Shared secret between the main backend and this service "
                           "(`RECOMMENDER_API_KEY`). Not checked when that variable is empty.",
        }


def _examples(*items: tuple[str, str, str]) -> list[OpenApiExample]:
    folder = Path(settings.BASE_DIR) / "examples"
    found = []
    for filename, name, summary in items:
        path = folder / filename
        if path.exists():
            found.append(OpenApiExample(name, summary=summary, value=json.loads(path.read_text("utf-8")),
                                        request_only=True))
    return found


_E400 = serializers.ErrorSerializer
_E413 = serializers.ErrorSerializer
_E422 = serializers.ErrorSerializer


def _responses(ok, *, not_found: bool = False) -> dict:
    out = {200: ok, 400: _E400, 413: _E413}
    if not_found:
        out[404] = serializers.ErrorSerializer
    return out


_OK = serializers.RecommendationResponseSerializer

TRENDING = extend_schema(
    tags=["Recommendations"], summary="Trending (popularity)",
    description="Time-decayed popularity from the interactions sent in the request.",
    request=serializers.TrendingRequestSerializer, responses=_responses(_OK),
    examples=_examples(("examples/trending.json", "Trending", "")),
)

HEALTH = extend_schema(
    tags=["Health"], summary="Liveness probe",
    responses={200: serializers.HealthSerializer},
)