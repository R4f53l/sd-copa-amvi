from django.urls import path

from . import views

app_name = "matches_api"

urlpatterns = [
    path("", views.MatchListViewSet.as_view(), name="match-list"),
    path(
        "<uuid:pk>/",
        views.MatchDetailViewSet.as_view(),
        name="match-detail",
    ),
    path("events/", views.MatchEventListViewSet.as_view(), name="event-list"),
    path(
        "statistics/",
        views.PlayerStatisticsView.as_view(),
        name="statistics",
    ),
]
