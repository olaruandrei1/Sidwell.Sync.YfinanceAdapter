from __future__ import annotations

from django.urls import path

from bridge.api.views import (
    AnalystTargetsView,
    FinancialsView,
    HealthView,
    KeyStatsView,
    LivePriceView,
    PricesView,
    ProfileView,
    RecommendationsView,
)

urlpatterns = [
    path("health", HealthView.as_view()),
    path("api/v1/prices", PricesView.as_view()),
    path("api/v1/live-prices", LivePriceView.as_view()),
    path("api/v1/live-price", LivePriceView.as_view()),
    path("api/v1/profile", ProfileView.as_view()),
    path("api/v1/financials", FinancialsView.as_view()),
    path("api/v1/analyst-targets", AnalystTargetsView.as_view()),
    path("api/v1/recommendations", RecommendationsView.as_view()),
    path("api/v1/key-stats", KeyStatsView.as_view()),
]
