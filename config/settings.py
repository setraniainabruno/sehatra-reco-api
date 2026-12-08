"""Django settings for the popularity recommender microservice.

The service is stateless and has no database: the main backend sends everything
the service needs with each request. Everything environment-specific is read
from environment variables (see `.env.example`).
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = BASE_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


# --------------------------------------------------------------------------
# Core
# --------------------------------------------------------------------------
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "insecure-dev-key")
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

# No auth/admin/sessions/contenttypes apps: they all need a database.
INSTALLED_APPS = [
    "rest_framework",
    "drf_spectacular",
    "recommender.apps.RecommenderConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {}  # intentionally empty: no database

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Requests carry the whole catalog and interactions: allow large JSON bodies.
DATA_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv("MAX_REQUEST_BYTES", str(50 * 1024 * 1024)))

# --------------------------------------------------------------------------
# Django REST framework: JSON only
# --------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "UNAUTHENTICATED_USER": None,
    "UNAUTHENTICATED_TOKEN": None,
}

# Shared secret with the main backend. Empty = authentication disabled (dev only).
RECOMMENDER_API_KEY = os.getenv("RECOMMENDER_API_KEY", "")

# --------------------------------------------------------------------------
# Recommender tunables (defaults = design document). Each can also be
# overridden per request through the `options` field.
# --------------------------------------------------------------------------
RECOMMENDER = {
    "popularity_half_life_days": float(os.getenv("POPULARITY_HALF_LIFE_DAYS", "14")),
    "like_weight": float(os.getenv("LIKE_WEIGHT", "3")),
    "dislike_weight": float(os.getenv("DISLIKE_WEIGHT", "3")),
    "view_min_progress": float(os.getenv("VIEW_MIN_PROGRESS", "5")),
    "rating_prior_count": float(os.getenv("RATING_PRIOR_COUNT", "5")),
    "rating_share": float(os.getenv("RATING_SHARE", "0.25")),
}

# Safety limits on the size of a request.
RECOMMENDER_MAX_CATALOG = int(os.getenv("MAX_CATALOG_SIZE", "5000"))
RECOMMENDER_MAX_INTERACTIONS = int(os.getenv("MAX_INTERACTIONS", "100000"))

# `manage.py test` (no label) runs the tests of every module found in src/.
TEST_RUNNER = "config.test_runner.SrcDiscoverRunner"

# --- API documentation (Swagger UI, ReDoc, OpenAPI schema) ---------------------------------
# Enabled by default in development (DJANGO_DEBUG=true). In production, set
# API_DOCS_ENABLED=true explicitly if you want to expose it.
API_DOCS_ENABLED = DEBUG

SPECTACULAR_SETTINGS = {
    "TITLE": "Popularity Microservice",
    "DESCRIPTION": (
        "Stateless service that calculates popularity scores for contents "
        "with a hybrid of weighted views, likes, dislikes and ratings (Bayesian average).\n\n"
        "**No database**: the main backend sends the catalog, the interactions and the user profile "
        "with every request."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": False,
    "SORT_OPERATIONS": False,
    "TAGS": [
        {"name": "Recommendations", "description": "Ranked lists: trending/popularity."},
        {"name": "Health", "description": "Liveness probe, no authentication."},
    ],
}