"""Rotas WebSocket para acompanhar partidas ao vivo."""

from django.urls import path

from .consumers import MatchConsumer

websocket_urlpatterns = [
    path("ws/matches/<uuid:match_id>/", MatchConsumer.as_asgi()),
]
