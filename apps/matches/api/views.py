"""Public, read-only API for matches, events and player statistics."""

from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.championships.models import Championship
from apps.championships.selectors import HIDDEN_STATUSES
from apps.matches import stats
from apps.matches.models import Match, MatchEvent
from apps.shared.validators import is_uuid

from .serializers import (
    MatchEventSerializer,
    MatchSerializer,
    PlayerStatisticsSerializer,
)


class MatchListViewSet(generics.ListAPIView):
    serializer_class = MatchSerializer
    filterset_fields = ("championship", "status", "stage", "round_number")
    ordering_fields = ("scheduled_at", "round_number", "status")

    def get_queryset(self):
        return Match.objects.select_related(
            "championship", "home_team__team", "away_team__team"
        ).exclude(status=Match.Status.CANCELED).exclude(
            championship__status__in=HIDDEN_STATUSES
        )


class MatchDetailViewSet(generics.RetrieveAPIView):
    serializer_class = MatchSerializer
    queryset = Match.objects.select_related(
        "championship", "home_team__team", "away_team__team"
    ).exclude(status=Match.Status.CANCELED).exclude(
        championship__status__in=HIDDEN_STATUSES
    )


class MatchEventListViewSet(generics.ListAPIView):
    serializer_class = MatchEventSerializer
    filterset_fields = ("match", "event_type", "team", "period", "is_canceled")
    ordering_fields = ("created_at", "period", "minute")

    def get_queryset(self):
        return MatchEvent.objects.select_related(
            "match__championship", "event_type", "team__team"
        ).prefetch_related(
            "participants__role",
            "participants__player_registration__player",
            "participants__player_registration__championship_team__team",
        ).filter(
            match__championship__status__in=(
                Championship.Status.REGISTRATION,
                Championship.Status.ONGOING,
                Championship.Status.FINISHED,
            )
        )


class PlayerStatisticsView(APIView):
    """Combined scorer, assist and discipline rankings for an edition."""

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="championship",
                type=OpenApiTypes.UUID,
                required=False,
                description=(
                    "Championship UUID; defaults to the featured edition."
                ),
            ),
            OpenApiParameter(
                name="team",
                type=OpenApiTypes.UUID,
                required=False,
                description="Limit rankings to a team's UUID.",
            ),
        ],
        responses=PlayerStatisticsSerializer,
        description=(
            "Returns top scorers, assists and disciplinary rankings. "
            "Only non-canceled events are counted."
        ),
    )
    def get(self, request):
        championship_id = request.query_params.get("championship")
        if championship_id:
            if not is_uuid(championship_id):
                raise ValidationError({"championship": "Invalid UUID."})
            championship = get_object_or_404(
                Championship.objects.exclude(status__in=HIDDEN_STATUSES),
                pk=championship_id,
            )
        else:
            from apps.championships.selectors import featured_championship

            championship = featured_championship()

        team_id = request.query_params.get("team")
        team = None
        if team_id:
            if not is_uuid(team_id):
                raise ValidationError({"team": "Invalid UUID."})
            from apps.teams.models import Team

            team = get_object_or_404(Team, pk=team_id)

        data = {
            "championship": championship.pk if championship else None,
            "scorers": (
                stats.top_scorers(championship, team=team)
                if championship else []
            ),
            "assists": (
                stats.top_assists(championship, team=team)
                if championship else []
            ),
            "discipline": (
                stats.disciplinary_ranking(championship, team=team)
                if championship else []
            ),
        }
        serializer = PlayerStatisticsSerializer(data)
        return Response(serializer.data)
