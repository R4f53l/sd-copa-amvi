"""
Organiza os titulares de um time no campo da súmula.

As linhas vão do ataque ao gol (atacantes primeiro), conforme o desenho do campo,
com o time atacando para cima. Titulares sem posição são colocados no meio-campo
para que ninguém desapareça do desenho.
"""

from apps.teams.models import Player

from .models import Lineup

ROW_ORDER = (
    Player.Position.FORWARD,
    Player.Position.MIDFIELDER,
    Player.Position.DEFENDER,
    Player.Position.GOALKEEPER,
)


def formation(lineup):
    """
    Retorna ``{"rows": [[entry, ...], ...], "shape": "4-4-2", "bench": [...]}``
    para uma lista de escalações ``Lineup`` de um time.
    """
    rows = {code: [] for code in ROW_ORDER}
    bench = []
    for entry in lineup:
        if entry.role != Lineup.Role.STARTER:
            bench.append(entry)
            continue
        code = entry.position
        if code not in rows:
            code = Player.Position.MIDFIELDER
        rows[code].append(entry)
    outfield = [
        len(rows[code])
        for code in reversed(ROW_ORDER)
        if code != Player.Position.GOALKEEPER and rows[code]
    ]
    return {
        "rows": [rows[code] for code in ROW_ORDER if rows[code]],
        "shape": "-".join(str(n) for n in outfield),
        "bench": bench,
    }
