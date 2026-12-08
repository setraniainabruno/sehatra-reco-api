from django.urls import path

from recommender.presentation.rest import views

app_name = "recommender"

urlpatterns = [
    path("recommendations/trending/", views.TrendingView.as_view(), name="trending"),
    path("health/", views.HealthView.as_view(), name="health"),
]