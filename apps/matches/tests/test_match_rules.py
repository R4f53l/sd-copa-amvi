from types import SimpleNamespace

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from django.urls import reverse

from apps.championships.models import ChampionshipTeam
from apps.matches import services
from apps.matches.admin import MatchAdmin
from apps.matches.models import EventRole, EventType, Lineup, Match
from apps.matches.tests.test_pages import MatchPagesTestCase

S = Match.Status


class RulesTestCase(MatchPagesTestCase):
    def setUp(self):
        self.set_lineups()

    def advance(self, *statuses):
        for status in statuses:
            self.match = services.advance_period(self.match, status)

    def score(self, team, number=9):
        services.record_event(
            self.match,
            event_type=EventType.objects.get(code="goal"),
            team=team,
            period=1,
            minute=10,
            recorded_by=self.official,
            participants={
                EventRole.objects.get(code="scorer"): self.lineup_of(
                    team, number
                )
            },
        )

    def entry(self, team):
        return ChampionshipTeam.objects.get(pk=team.pk)


class KnockoutDrawTests(RulesTestCase):
    def setUp(self):
        super().setUp()
        Match.objects.filter(pk=self.match.pk).update(
            stage=Match.Stage.SEMI_FINAL
        )
        self.match.refresh_from_db()
        self.advance(S.FIRST_HALF, S.HALF_TIME, S.SECOND_HALF)

    def test_tied_knockout_match_cannot_finish(self):
        with self.assertRaises(ValidationError):
            services.finish_match(self.match)
        self.advance(S.EXTRA_TIME)
        with self.assertRaises(ValidationError):
            services.finish_match(self.match)
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, S.EXTRA_TIME)

    def test_knockout_match_with_a_winner_finishes(self):
        self.score(self.home)
        services.finish_match(self.match)
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, S.FINISHED)

    def test_group_stage_draw_is_still_allowed(self):
        Match.objects.filter(pk=self.match.pk).update(stage=Match.Stage.GROUP)
        self.match.refresh_from_db()
        services.finish_match(self.match)
        self.assertEqual(self.entry(self.home).draws, 1)


class ResultCorrectionTests(RulesTestCase):
    """Editing a finished match keeps the standings right."""

    def setUp(self):
        super().setUp()
        self.advance(S.FIRST_HALF, S.HALF_TIME, S.SECOND_HALF)
        services.finish_match(self.match)  # 0-0: one point each
        self.match.refresh_from_db()

    def test_saving_from_the_edit_page_recomputes_standings(self):
        # Simulate stale standings, then save the fixture form.
        ChampionshipTeam.objects.filter(pk=self.home.pk).update(points=99)
        self.login(self.admin)
        response = self.client.post(
            reverse("matches:update", args=[self.match.pk]),
            {
                "home_team": str(self.home.pk),
                "away_team": str(self.away.pk),
                "stage": Match.Stage.GROUP,
                "round_number": "1",
                "scheduled_at": "2026-10-20T16:00",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.entry(self.home).points, 1)

    def test_score_corrected_in_the_admin_updates_standings(self):
        model_admin = MatchAdmin(Match, admin.site)
        request = RequestFactory().post("/")
        request.user = self.admin

        self.match.home_score = 2  # typed by an administrator
        model_admin.save_model(request, self.match, form=None, change=True)
        model_admin.save_related(
            request,
            form=SimpleNamespace(instance=self.match, save_m2m=lambda: None),
            formsets=[],
            change=True,
        )

        self.match.refresh_from_db()
        self.assertEqual(self.match.home_score, 2)  # typed score is kept
        self.assertEqual(self.entry(self.home).points, 3)
        self.assertEqual(self.entry(self.away).points, 0)


class LineupCaptainTests(MatchPagesTestCase):
    """Every team sheet needs exactly one captain, chosen among starters."""

    def setUp(self):
        self.login(self.official)
        self.url = reverse("matches:lineup", args=[self.match.pk, "home"])

    def post(self, **kwargs):
        return self.client.post(
            self.url, self.lineup_post_data(self.home, **kwargs)
        )

    def assert_rejected(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["formset"].non_form_errors())
        self.assertFalse(self.match.lineups.exists())

    def test_lineup_without_captain_is_rejected(self):
        self.assert_rejected(self.post(captain=0))

    def test_captain_must_be_a_starter(self):
        # 11 starters, 3 substitutes: player 12 is the first substitute.
        self.assert_rejected(self.post(captain=12))

    def test_lineup_with_one_starter_captain_is_saved(self):
        response = self.post(captain=1)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.match.lineups.filter(is_captain=True).count(), 1)

    def test_service_also_requires_a_captain(self):
        entries = [
            {
                "registration": registration,
                "role": Lineup.Role.STARTER,
                "shirt_number": registration.shirt_number,
                "position": "",
                "is_captain": False,
            }
            for registration in services.lineup_candidates(
                self.match, self.home
            )[:11]
        ]
        with self.assertRaises(ValidationError):
            services.save_lineup(self.match, self.home, entries)
        self.assertFalse(self.match.lineups.exists())
