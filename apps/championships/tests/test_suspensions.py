from apps.championships.models import PlayerRegistration
from apps.championships.services import recompute_standings
from apps.matches import services
from apps.matches.models import EventRole, EventType, Match
from apps.matches.tests.test_pages import MatchPagesTestCase, aware

S = Match.Status


class SuspensionTests(MatchPagesTestCase):
    """Automatic suspensions are applied once per card threshold.

    Finishing a match recomputes the standings and the suspensions, so the
    rule must not suspend again a player already released by an
    administrator for cards that were already "paid".
    """

    def setUp(self):
        self.championship.yellow_cards_for_suspension = 2
        self.championship.save(update_fields=["yellow_cards_for_suspension"])
        self.booked = EventRole.objects.get(code="booked-player")
        self.set_lineups()
        self.registration_id = self.lineup_of(
            self.home, 5
        ).player_registration_id

    def play(self, match, *card_codes):
        """Play ``match`` giving player #5 the cards, then finish it."""
        for status in (S.FIRST_HALF,):
            match = services.advance_period(match, status)
        for minute, code in enumerate(card_codes, start=10):
            services.record_event(
                match,
                event_type=EventType.objects.get(code=code),
                team=self.home,
                period=1,
                minute=minute,
                recorded_by=self.official,
                participants={
                    self.booked: match.lineups.get(
                        player_registration_id=self.registration_id
                    )
                },
            )
        for status in (S.HALF_TIME, S.SECOND_HALF):
            match = services.advance_period(match, status)
        return services.finish_match(match)

    def new_match(self, day):
        match = Match.objects.create(
            championship=self.championship,
            home_team=self.home,
            away_team=self.away,
            round_number=day,
            scheduled_at=aware(2026, 10, day, 16, 0),
        )
        for lineup in self.match.lineups.all():
            lineup.pk = None
            lineup.match = match
            lineup.save()
        return match

    def registration(self):
        return PlayerRegistration.objects.get(pk=self.registration_id)

    def release(self):
        PlayerRegistration.objects.filter(pk=self.registration_id).update(
            status=PlayerRegistration.Status.ACTIVE
        )

    def test_finishing_a_match_suspends_at_the_threshold(self):
        self.play(self.match, "yellow-card", "yellow-card")
        registration = self.registration()
        self.assertEqual(
            registration.status, PlayerRegistration.Status.SUSPENDED
        )
        self.assertEqual(registration.yellow_suspensions_applied, 1)

    def test_released_player_is_not_suspended_again_for_old_cards(self):
        self.play(self.match, "yellow-card", "yellow-card")
        self.release()
        # Finishing any other match recomputes the whole championship.
        self.play(self.new_match(21))
        recompute_standings(self.championship)
        self.assertEqual(
            self.registration().status, PlayerRegistration.Status.ACTIVE
        )

    def test_next_threshold_suspends_again(self):
        self.play(self.match, "yellow-card", "yellow-card")
        self.release()
        self.play(self.new_match(21), "yellow-card")
        self.assertEqual(
            self.registration().status, PlayerRegistration.Status.ACTIVE
        )
        self.play(self.new_match(22), "yellow-card")
        registration = self.registration()
        self.assertEqual(
            registration.status, PlayerRegistration.Status.SUSPENDED
        )
        self.assertEqual(registration.yellow_suspensions_applied, 2)

    def test_red_card_suspends(self):
        self.play(self.match, "red-card")
        registration = self.registration()
        self.assertEqual(
            registration.status, PlayerRegistration.Status.SUSPENDED
        )
        self.assertEqual(registration.red_suspensions_applied, 1)

    def test_suspended_player_is_kept_off_the_next_lineup(self):
        self.play(self.match, "red-card")
        next_match = Match.objects.create(
            championship=self.championship,
            home_team=self.home,
            away_team=self.away,
            round_number=2,
            scheduled_at=aware(2026, 10, 27, 16, 0),
        )
        candidates = services.lineup_candidates(next_match, self.home)
        self.assertNotIn(self.registration(), candidates)
