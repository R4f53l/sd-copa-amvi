from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.matches.formation import formation
from apps.matches.models import Lineup


def entry(position, role=Lineup.Role.STARTER):
    return SimpleNamespace(position=position, role=role)


class FormationTests(SimpleTestCase):
    def test_rows_go_from_attack_to_goal_with_shape(self):
        lineup = (
            [entry("GK")]
            + [entry("DF")] * 4
            + [entry("MF")] * 4
            + [entry("FW")] * 2
            + [entry("FW", Lineup.Role.SUBSTITUTE)]
        )
        result = formation(lineup)

        self.assertEqual(result["shape"], "4-4-2")
        self.assertEqual([len(row) for row in result["rows"]], [2, 4, 4, 1])
        self.assertEqual(result["rows"][-1][0].position, "GK")
        self.assertEqual(len(result["bench"]), 1)

    def test_starters_without_position_play_in_midfield(self):
        result = formation([entry("GK"), entry(""), entry("DF")])

        self.assertEqual(result["shape"], "1-1")
        self.assertEqual(len(result["rows"]), 3)

    def test_empty_lineup(self):
        self.assertEqual(
            formation([]), {"rows": [], "shape": "", "bench": []}
        )
