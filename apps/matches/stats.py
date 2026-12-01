"""
Rankings individuais de um campeonato, calculados a partir das ocorrências das partidas.

Cada consulta agrega os dados no banco (uma consulta por ranking) e conta apenas
ocorrências não canceladas. Gols contra e cobranças da disputa de pênaltis não
entram na artilharia.
"""

from django.db.models import Count, Q

from apps.championships.models import PlayerRegistration

from .models import EventType

DEFAULT_LIMIT = 10

SCORER = "scorer"
ASSIST = "assist"
BOOKED = "booked-player"


def _valid(role_code, **event_filters):
    """Filtra as participações do jogador pelo código de função ``role_code``."""
    conditions = {
        "event_participations__role__code": role_code,
        "event_participations__event__is_canceled": False,
    }
    conditions.update(
        {
            f"event_participations__event__{key}": value
            for key, value in event_filters.items()
        }
    )
    return Q(**conditions)


def _registrations(championship, team=None):
    queryset = PlayerRegistration.objects.filter(
        championship_team__championship=championship
    ).select_related("player", "championship_team__team")
    if team is not None:
        queryset = queryset.filter(championship_team__team=team)
    return queryset


def top_scorers(championship, *, team=None, limit=DEFAULT_LIMIT):
    goals = Count(
        "event_participations",
        filter=_valid(
            SCORER,
            event_type__score_effect=EventType.ScoreEffect.FOR_TEAM,
        ),
    )
    return (
        _registrations(championship, team)
        .annotate(total=goals)
        .filter(total__gt=0)
        .order_by("-total", "player__full_name")[:limit]
    )


def top_assists(championship, *, team=None, limit=DEFAULT_LIMIT):
    assists = Count("event_participations", filter=_valid(ASSIST))
    return (
        _registrations(championship, team)
        .annotate(total=assists)
        .filter(total__gt=0)
        .order_by("-total", "player__full_name")[:limit]
    )


def disciplinary_ranking(championship, *, team=None, limit=DEFAULT_LIMIT):
    """Ordena os jogadores primeiro por cartões vermelhos e depois por amarelos."""
    yellow = Count(
        "event_participations",
        filter=_valid(BOOKED, event_type__counts_as_yellow_card=True),
    )
    red = Count(
        "event_participations",
        filter=_valid(BOOKED, event_type__counts_as_red_card=True),
    )
    return (
        _registrations(championship, team)
        .annotate(yellow=yellow, red=red)
        .filter(Q(yellow__gt=0) | Q(red__gt=0))
        .order_by("-red", "-yellow", "player__full_name")[:limit]
    )
