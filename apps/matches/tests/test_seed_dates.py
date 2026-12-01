from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.championships.models import Championship
from apps.matches.models import Match


def seed():
    call_command("seed_demo", stdout=StringIO())


def demo_match():
    return Match.objects.get(
        home_team__team__slug="oeiras",
        away_team__team__slug="sep",
        round_number=2,
    )


class SeedDatesTests(TestCase):
    """The demo data must work on whatever day it is loaded."""

    def test_demo_match_is_today_and_inside_the_championship(self):
        seed()
        match = demo_match()
        championship = Championship.objects.get()
        today = timezone.localdate()

        self.assertEqual(match.status, Match.Status.SCHEDULED)
        self.assertGreaterEqual(match.scheduled_at, timezone.now())
        self.assertLessEqual(
            timezone.localdate(match.scheduled_at), today + timedelta(days=1)
        )
        self.assertLessEqual(championship.start_date, today)
        self.assertGreaterEqual(championship.end_date, today)

        # Moving the match to any time today passes the model validation.
        match.scheduled_at = timezone.now()
        match.full_clean()

    def test_finished_matches_are_in_the_past(self):
        seed()
        finished = Match.objects.filter(status=Match.Status.FINISHED)
        self.assertEqual(finished.count(), 2)
        for match in finished:
            self.assertLess(match.scheduled_at, timezone.now())

    def test_running_again_tomorrow_moves_only_upcoming_matches(self):
        seed()
        finished_dates = dict(
            Match.objects.filter(status=Match.Status.FINISHED).values_list(
                "pk", "scheduled_at"
            )
        )
        total = Match.objects.count()

        tomorrow = timezone.localtime() + timedelta(days=1)
        with (
            mock.patch(
                "django.utils.timezone.localdate",
                return_value=tomorrow.date(),
            ),
            mock.patch(
                "django.utils.timezone.localtime", return_value=tomorrow
            ),
        ):
            seed()

        self.assertEqual(Match.objects.count(), total)  # no duplicates
        self.assertEqual(
            timezone.localdate(demo_match().scheduled_at),
            (tomorrow + timedelta(hours=1)).date(),
        )
        for pk, scheduled_at in finished_dates.items():
            self.assertEqual(
                Match.objects.get(pk=pk).scheduled_at, scheduled_at
            )
        championship = Championship.objects.get()
        self.assertGreaterEqual(championship.end_date, tomorrow.date())
