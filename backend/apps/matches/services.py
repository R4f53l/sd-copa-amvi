"""
Regras de negócio da súmula: escalações, ocorrências e placar consolidado.

As views (e futuramente a API REST) chamam estas funções em vez de alterar
os modelos diretamente. Assim, todos os pontos de entrada seguem as
mesmas regras.
"""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.championships.models import PlayerRegistration

from .models import EventType, Lineup, Match, MatchEvent, MatchEventParticipant

logger = logging.getLogger(__name__)

# Regra do jogo: uma partida não pode começar com menos de 7 jogadores.
MIN_STARTERS = 7
MAX_STARTERS = 11

# Funções que não precisam ser preenchidas ao registrar uma ocorrência.
OPTIONAL_ROLES = frozenset({"assist", "goalkeeper"})
# Funções exercidas por alguém do *outro* time (por exemplo, o goleiro
# que defende uma cobrança de pênalti).
OPPONENT_ROLES = frozenset({"goalkeeper"})

SHOOTOUT_GOAL = "shootout-goal"

LOCKED_STATUSES = frozenset({Match.Status.FINISHED, Match.Status.CANCELED})

NEXT_PERIODS = {
    Match.Status.SCHEDULED: (Match.Status.FIRST_HALF,),
    Match.Status.FIRST_HALF: (Match.Status.HALF_TIME,),
    Match.Status.HALF_TIME: (Match.Status.SECOND_HALF,),
    Match.Status.SECOND_HALF: (Match.Status.EXTRA_TIME, Match.Status.FINISHED),
    Match.Status.EXTRA_TIME: (Match.Status.PENALTIES, Match.Status.FINISHED),
    Match.Status.PENALTIES: (Match.Status.FINISHED,),
}


def _match_group_name(match_id):
    return f"match-{match_id}"


async def _send_match_update(match_id):
    channel_layer = get_channel_layer()
    if channel_layer is not None:
        await channel_layer.group_send(
            _match_group_name(match_id), {"type": "match.updated"}
        )


def broadcast_match_update(match_id):
    # Avisa quem acompanha a partida ao vivo após confirmar a transação.
    if get_channel_layer() is not None:
        try:
            async_to_sync(_send_match_update)(match_id)
        except Exception:  # noqa: BLE001 - falhas ao avisar não podem impedir o salvamento
            logger.exception(
                "Could not broadcast update for match %s", match_id
            )


def _broadcast_on_commit(match_id):
    transaction.on_commit(lambda: broadcast_match_update(match_id))


def is_locked(match):
    # Partidas encerradas ou canceladas têm a súmula bloqueada.
    return match.status in LOCKED_STATUSES


def ensure_editable(match):
    if is_locked(match):
        raise ValidationError(
            _("The match sheet is closed for finished or canceled matches.")
        )


def _lock_match(match_id):
    """
    Busca novamente a partida e mantém um bloqueio na linha até o fim
    da transação.

    Qualquer alteração na súmula (ocorrências, períodos ou encerramento) obtém
    esse bloqueio primeiro. Assim, requisições simultâneas são processadas em
    sequência e sempre veem o estado mais recente já confirmado.
    """
    return Match.objects.select_for_update().get(pk=match_id)


# ---------------------------------------------------------------------------
# Escalações
# ---------------------------------------------------------------------------


def lineup_candidates(match, team):
    """
    Inscrições que podem aparecer na súmula do time: todos os jogadores ativos
    e também quem já estiver listado, para permitir sua remoção mesmo que a
    inscrição tenha mudado depois.
    """
    listed_ids = match.lineups.filter(team=team).values(
        "player_registration_id"
    )
    return (
        PlayerRegistration.objects.filter(championship_team=team)
        .filter(
            Q(status=PlayerRegistration.Status.ACTIVE) | Q(pk__in=listed_ids)
        )
        .select_related("player")
        .order_by("shirt_number", "player__full_name")
    )


def registrations_with_events(match, team):
    """Lista jogadores do time em ocorrências não canceladas da partida."""
    return set(
        MatchEventParticipant.objects.filter(
            event__match=match,
            event__is_canceled=False,
            player_registration__championship_team=team,
        ).values_list("player_registration_id", flat=True)
    )


@transaction.atomic
def save_lineup(match, team, entries):
    """
    Substitui a escalação do time na súmula.

    ``entries`` é uma lista de dicionários com ``registration``, ``role``,
    ``shirt_number``, ``position`` e ``is_captain``. A validação fica em
    ``LineupFormSet``; esta função apenas salva o resultado.
    """
    ensure_editable(match)
    unavailable = [
        entry["registration"]
        for entry in entries
        if entry["registration"].championship_team_id != team.pk
        or entry["registration"].status != PlayerRegistration.Status.ACTIVE
    ]
    if unavailable:
        raise ValidationError(
            _("Only active players registered for this team may be listed.")
        )
    match.lineups.filter(team=team).delete()
    Lineup.objects.bulk_create(
        Lineup(
            match=match,
            team=team,
            player_registration=entry["registration"],
            role=entry["role"],
            shirt_number=entry["shirt_number"],
            position=entry["position"],
            is_captain=entry["is_captain"],
        )
        for entry in entries
    )


# ---------------------------------------------------------------------------
# Ocorrências
# ---------------------------------------------------------------------------


def validate_participants(match, event_type, team, participants):
    """
    ``participants`` relaciona cada ``EventRole`` a uma escalação ``Lineup``
    (ou ``None``). Em caso de erro, gera ``ValidationError`` usando o
    código da função.
    """
    errors = {}
    seen = {}
    allowed_roles = {role.pk: role for role in event_type.allowed_roles.all()}
    for role in participants:
        if role.pk not in allowed_roles:
            errors[role.code] = _("This role is not allowed for this event.")
    for role in allowed_roles.values():
        if role not in participants and role.code not in OPTIONAL_ROLES:
            errors[role.code] = _("This field is required.")
    for role, lineup in participants.items():
        if role.pk not in allowed_roles:
            continue
        if lineup is None:
            if role.code not in OPTIONAL_ROLES:
                errors[role.code] = _("This field is required.")
            continue
        if lineup.match_id != match.pk:
            errors[role.code] = _(
                "Player is not on the match sheet for this match."
            )
            continue
        if team is not None:
            same_team = lineup.team_id == team.pk
            if role.code in OPPONENT_ROLES and same_team:
                errors[role.code] = _("Choose a player from the other team.")
            elif role.code not in OPPONENT_ROLES and not same_team:
                errors[role.code] = _("Choose a player from the event's team.")
        registration_id = lineup.player_registration_id
        if registration_id in seen:
            errors[role.code] = _(
                "The same player cannot have two roles in one event."
            )
        seen[registration_id] = role
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def record_event(
    match,
    *,
    event_type,
    team,
    period,
    minute,
    recorded_by,
    stoppage_minute=0,
    description="",
    participants=None,
):
    """Registra uma ocorrência com seus participantes e atualiza o placar.

    ``recorded_by`` identifica quem fez o registro, mantendo o histórico.
    """
    # Bloqueia a linha da partida para serializar ocorrências registradas ao
    # mesmo tempo: a segunda transação espera e recalcula o placar
    # depois que a primeira termina.
    match = _lock_match(match.pk)
    ensure_editable(match)
    participants = participants or {}
    validate_participants(match, event_type, team, participants)

    event = MatchEvent(
        match=match,
        event_type=event_type,
        team=team,
        period=period,
        minute=minute,
        stoppage_minute=stoppage_minute,
        description=description,
        recorded_by=recorded_by,
    )
    event.full_clean()
    event.save()
    MatchEventParticipant.objects.bulk_create(
        MatchEventParticipant(
            event=event,
            role=role,
            player_registration_id=lineup.player_registration_id,
        )
        for role, lineup in participants.items()
        if lineup is not None
    )
    recompute_score(match)
    return event


@transaction.atomic
def cancel_event(event, *, reason, canceled_by=None):
    """Cancela a ocorrência sem apagá-la e atualiza o placar.

    O histórico da ocorrência é preservado.
    """
    # Mantém a mesma ordem de bloqueio de record_event (primeiro a partida)
    # para evitar deadlocks. Depois, busca a ocorrência novamente para
    # detectar uma segunda tentativa de cancelamento.
    match = _lock_match(event.match_id)
    ensure_editable(match)
    event = MatchEvent.objects.select_for_update().get(pk=event.pk)
    event.match = match
    if event.is_canceled:
        raise ValidationError(_("This event has already been canceled."))
    event.is_canceled = True
    event.canceled_by = canceled_by
    event.canceled_at = timezone.now()
    event.cancel_reason = reason
    event.save(
        update_fields=[
            "is_canceled",
            "canceled_by",
            "canceled_at",
            "cancel_reason",
            "updated_at",
        ]
    )
    recompute_score(event.match)
    return event


@transaction.atomic
def advance_period(match, target_status):
    """Avança a partida pelos períodos permitidos e rejeita mudanças inválidas.
    """
    match = _lock_match(match.pk)
    allowed = NEXT_PERIODS.get(match.status, ())
    if target_status not in allowed or target_status == Match.Status.FINISHED:
        raise ValidationError(_("This period transition is not allowed."))
    fields = ["status", "updated_at"]
    if target_status == Match.Status.FIRST_HALF and match.started_at is None:
        match.started_at = timezone.now()
        fields.append("started_at")
    match.status = target_status
    match.save(update_fields=fields)
    _broadcast_on_commit(match.pk)
    return match


@transaction.atomic
def finish_match(
    match, *, walkover=False, home_score=None, away_score=None
):
    """Encerra a partida e atualiza classificação e suspensões em conjunto.

    O placar do W.O. é informado explicitamente porque o regulamento define
    esse resultado administrativo.
    """
    from apps.championships.services import recompute_standings

    match = Match.objects.select_for_update().select_related(
        "championship"
    ).get(pk=match.pk)
    if match.status in LOCKED_STATUSES:
        raise ValidationError(_("This match is already closed."))

    if walkover:
        if match.status != Match.Status.SCHEDULED:
            raise ValidationError(
                _("A walkover can only be recorded before the match starts.")
            )
        if (
            home_score is None
            or away_score is None
            or home_score == away_score
        ):
            raise ValidationError(
                _("A walkover needs an explicit, non-draw score.")
            )
        if match.events.filter(is_canceled=False).exists():
            raise ValidationError(
                _("A walkover cannot include recorded match events.")
            )
        if not (0 <= home_score <= 99 and 0 <= away_score <= 99):
            raise ValidationError(
                _("Walkover scores must be between 0 and 99.")
            )
        match.home_score = home_score
        match.away_score = away_score
        match.home_penalty_score = None
        match.away_penalty_score = None
        match.is_walkover = True
        match.status = Match.Status.FINISHED
        match.finished_at = timezone.now()
        fields = [
            "home_score",
            "away_score",
            "home_penalty_score",
            "away_penalty_score",
            "is_walkover",
            "status",
            "finished_at",
            "updated_at",
        ]
        if match.started_at is None:
            match.started_at = match.finished_at
            fields.append("started_at")
        match.save(update_fields=fields)
    else:
        recompute_score(match, notify=False)
        if Match.Status.FINISHED not in NEXT_PERIODS.get(match.status, ()):
            raise ValidationError(_("The match cannot be finished yet."))
        if match.status == Match.Status.PENALTIES and (
            match.home_penalty_score is None
            or match.away_penalty_score is None
            or match.home_penalty_score == match.away_penalty_score
        ):
            raise ValidationError(
                _(
                    "A penalty shoot-out must have a winner before finishing."
                )
            )
        match.status = Match.Status.FINISHED
        match.finished_at = timezone.now()
        match.save(update_fields=["status", "finished_at", "updated_at"])

    recompute_standings(match.championship)
    _broadcast_on_commit(match.pk)
    return match


def recompute_score(match, *, notify=True):
    """
    Recalcula o placar consolidado a partir das ocorrências não canceladas.

    Recalcular, em vez de incrementar, mantém o placar correto após
    cancelamentos. O custo é baixo, pois uma partida tem poucas dezenas
    de ocorrências no máximo.
    """
    home = away = 0
    home_shootout = away_shootout = 0
    has_shootout = False

    events = match.events.filter(is_canceled=False).select_related(
        "event_type"
    )
    for event in events:
        is_home = event.team_id == match.home_team_id
        effect = event.event_type.score_effect
        if effect == EventType.ScoreEffect.FOR_TEAM:
            home, away = (home + 1, away) if is_home else (home, away + 1)
        elif effect == EventType.ScoreEffect.FOR_OPPONENT:
            home, away = (home, away + 1) if is_home else (home + 1, away)
        if event.event_type.category == EventType.Category.SHOOTOUT:
            has_shootout = True
            if event.event_type.code == SHOOTOUT_GOAL:
                if is_home:
                    home_shootout += 1
                else:
                    away_shootout += 1

    match.home_score = home
    match.away_score = away
    match.home_penalty_score = home_shootout if has_shootout else None
    match.away_penalty_score = away_shootout if has_shootout else None
    match.save(
        update_fields=[
            "home_score",
            "away_score",
            "home_penalty_score",
            "away_penalty_score",
            "updated_at",
        ]
    )
    if notify:
        _broadcast_on_commit(match.pk)
