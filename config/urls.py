"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

from recommender.presentation.rest.views import HealthView


def docs_urlpatterns(enabled: bool) -> list:
    """OpenAPI schema + Swagger UI + ReDoc. Public (the schema contains no data), switchable."""
    if not enabled:
        return []
    public = {"authentication_classes": [], "permission_classes": [AllowAny]}
    return [
        path("api/schema/", SpectacularAPIView.as_view(**public), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", **public), name="swagger-ui"),
        path("api/redoc/", SpectacularRedocView.as_view(url_name="schema", **public), name="redoc"),
    ]


urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("api/v1/", include("recommender.presentation.rest.urls")),
    *docs_urlpatterns(settings.API_DOCS_ENABLED),
]