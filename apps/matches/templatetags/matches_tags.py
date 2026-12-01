"""Recursos de template das páginas de partidas (ícones, status e transmissão)."""

import re

from django import template

from apps.matches.models import EventType, Match

register = template.Library()

# símbolos do sprite (templates/includes/icons.svg) para cada tipo de ocorrência.
# um EventType pode substituí-los pelo campo ``icon``, que recebe o nome do símbolo.
EVENT_ICONS = {
    "goal": "ball",
    "penalty-goal": "ball",
    "own-goal": "ball",
    "penalty-missed": "miss",
    "yellow-card": "card",
    "second-yellow-card": "cards",
    "red-card": "card",
    "substitution": "swap",
    "shootout-goal": "goal",
    "shootout-missed": "miss",
    "period-start": "kickoff",
    "period-end": "halftime",
}
CATEGORY_ICONS = {
    EventType.Category.SCORING: "ball",
    EventType.Category.DISCIPLINARY: "card",
    EventType.Category.SUBSTITUTION: "swap",
    EventType.Category.SHOOTOUT: "goal",
    EventType.Category.MATCH_FLOW: "whistle",
}
KNOWN_ICONS = set(EVENT_ICONS.values()) | set(CATEGORY_ICONS.values())

# Família de cores da ocorrência (sufixo da classe CSS ``tone-…``).
EVENT_TONES = {
    "goal": "goal",
    "penalty-goal": "goal",
    "shootout-goal": "goal",
    "own-goal": "own",
    "yellow-card": "yellow",
    "second-yellow-card": "yellow",
    "red-card": "red",
}

STATUS_CLASSES = {
    Match.Status.SCHEDULED: "is-scheduled",
    Match.Status.FINISHED: "is-finished",
    Match.Status.POSTPONED: "is-off",
    Match.Status.CANCELED: "is-off",
}


@register.filter
def event_icon(event_type):
    if event_type.icon in KNOWN_ICONS:
        return event_type.icon
    return EVENT_ICONS.get(
        event_type.code, CATEGORY_ICONS.get(event_type.category, "whistle")
    )


@register.filter
def event_tone(event_type):
    if event_type.code in EVENT_TONES:
        return EVENT_TONES[event_type.code]
    if event_type.counts_as_red_card:
        return "red"
    if event_type.counts_as_yellow_card:
        return "yellow"
    if event_type.score_effect == EventType.ScoreEffect.FOR_TEAM:
        return "goal"
    return "neutral"


@register.filter
def status_class(match):
    if match.is_live:
        return "is-live"
    return STATUS_CLASSES.get(match.status, "")


YOUTUBE_VIDEO = re.compile(
    r"^https?://(?:www\.|m\.)?"
    r"(?:youtube\.com/(?:watch\?(?:[^#]*&)?v=|live/|embed/|shorts/)"
    r"|youtu\.be/)"
    r"(?P<id>[\w-]{11})"
)


@register.filter
def youtube_embed_url(url):
    """Gera uma URL de incorporação mais privada para o YouTube, ou "" se não servir."""
    match = YOUTUBE_VIDEO.match(url or "")
    if match is None:
        return ""
    return f"https://www.youtube-nocookie.com/embed/{match['id']}"
