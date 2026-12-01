"""Consultas somente de leitura sobre campeonatos, compartilhadas por páginas."""

from .models import Championship

# Edições em rascunho ainda não foram publicadas; edições canceladas ficam ocultas.
HIDDEN_STATUSES = (Championship.Status.DRAFT, Championship.Status.CANCELED)


def public_championships():    
    return Championship.objects.exclude(status__in=HIDDEN_STATUSES).order_by(
        "-season", "name"
    )


def featured_championship():    
    editions = public_championships()
    return (
        editions.filter(status=Championship.Status.ONGOING).first()
        or editions.order_by("-season", "-start_date").first()
    )
