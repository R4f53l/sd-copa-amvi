"""Read-only API representations for matches, events and player rankings."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.matches.models import Match, MatchEvent, MatchEventParticipant


class MatchSerializer(serializers.ModelSerializer):
    home_team = serializers.CharField(source="home_team.team.name")
    away_team = serializers.CharField(source="away_team.team.name")
    home_team_id = serializers.UUIDField(read_only=True)
    away_team_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Match
        fields = (
            "id",
            "championship",
            "stage",
            "round_number",
            "scheduled_at",
            "status",
            "home_team",
            "home_team_id",
            "away_team",
            "away_team_id",
            "home_score",
            "away_score",
            "home_penalty_score",
            "away_penalty_score",
            "is_walkover",
            "started_at",
            "finished_at",
        )


class MatchEventParticipantSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="role.code")
    player = serializers.CharField(
        source="player_registration.player.full_name"
    )
    player_id = serializers.UUIDField(
        source="player_registration.player_id", read_only=True
    )
    team = serializers.CharField(
        source="player_registration.championship_team.team.name"
    )

    class Meta:
        model = MatchEventParticipant
        fields = ("role", "player", "player_id", "team")


class MatchEventSerializer(serializers.ModelSerializer):
    event_type = serializers.CharField(source="event_type.code")
    team = serializers.CharField(source="team.team.name", allow_null=True)
    participants = MatchEventParticipantSerializer(many=True, read_only=True)

    class Meta:
        model = MatchEvent
        fields = (
            "id",
            "match",
            "event_type",
            "team",
            "period",
            "minute",
            "stoppage_minute",
            "description",
            "is_canceled",
            "cancel_reason",
            "participants",
            "created_at",
            "updated_at",
        )


class PlayerRankingEntrySerializer(serializers.Serializer):
    registration_id = serializers.UUIDField(source="pk")
    player = serializers.CharField(source="player.full_name")
    team = serializers.CharField(source="championship_team.team.name")
    team_id = serializers.UUIDField(source="championship_team.team_id")
    group = serializers.CharField(source="championship_team.group")
    total = serializers.SerializerMethodField()
    yellow = serializers.SerializerMethodField()
    red = serializers.SerializerMethodField()

    @extend_schema_field({"type": "integer", "nullable": True})
    def get_total(self, entry) -> int | None:
        return getattr(entry, "total", None)

    @extend_schema_field({"type": "integer", "nullable": True})
    def get_yellow(self, entry) -> int | None:
        return getattr(entry, "yellow", None)

    @extend_schema_field({"type": "integer", "nullable": True})
    def get_red(self, entry) -> int | None:
        return getattr(entry, "red", None)


class PlayerStatisticsSerializer(serializers.Serializer):
    championship = serializers.UUIDField(allow_null=True)
    scorers = PlayerRankingEntrySerializer(many=True)
    assists = PlayerRankingEntrySerializer(many=True)
    discipline = PlayerRankingEntrySerializer(many=True)
