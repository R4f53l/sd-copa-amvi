"""
Arrange a team's starters on the pitch for the match sheet.

Rows go from attack to goal (forwards first), the way the pitch is drawn
with the team attacking upwards. Starters without a position fall into
midfield so nobody disappears from the drawing.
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
    ``{"rows": [[entry, ...], ...], "shape": "4-4-2", "bench": [...]}``
    for a list of ``Lineup`` entries of one team.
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
