"""WebSocket routes for the live match feed."""

from django.urls import path

from .consumers import MatchConsumer

websocket_urlpatterns = [
    path("ws/matches/<uuid:match_id>/", MatchConsumer.as_asgi()),
]
