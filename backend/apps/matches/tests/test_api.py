from django.urls import reverse

from apps.championships.models import Championship
from apps.matches import services
from apps.matches.models import EventType
from apps.matches.tests.test_pages import MatchPagesTestCase


class MatchApiTests(MatchPagesTestCase):
    def setUp(self):
        Championship.objects.filter(pk=self.championship.pk).update(
            status=Championship.Status.ONGOING
        )
        self.set_lineups()

    def test_matches_and_events_are_public_read_only_endpoints(self):
        match_url = "/api/v1/matches/"
        self.assertEqual(self.client.get(match_url).status_code, 200)
        self.assertEqual(
            self.client.get(match_url).json()["results"][0]["id"],
            str(self.match.pk),
        )
        self.assertEqual(self.client.post(match_url, {}).status_code, 401)

        services.record_event(
            self.match,
            event_type=EventType.objects.get(code="goal"),
            team=self.home,
            period=1,
            minute=12,
            recorded_by=self.official,
            participants={
                self._role("scorer"): self.lineup_of(self.home, 9),
            },
        )
        event_response = self.client.get("/api/v1/matches/events/")
        self.assertEqual(event_response.status_code, 200)
        event = event_response.json()["results"][0]
        self.assertEqual(event["event_type"], "goal")
        self.assertEqual(event["participants"][0]["player"], "PIC Jogador 9")

    def test_player_statistics_endpoint_returns_all_three_rankings(self):
        services.record_event(
            self.match,
            event_type=EventType.objects.get(code="goal"),
            team=self.home,
            period=1,
            minute=12,
            recorded_by=self.official,
            participants={
                self._role("scorer"): self.lineup_of(self.home, 9),
                self._role("assist"): self.lineup_of(self.home, 10),
            },
        )
        response = self.client.get(
            reverse("matches_api:statistics"),
            {"championship": str(self.championship.pk)},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["championship"], str(self.championship.pk))
        self.assertEqual(data["scorers"][0]["player"], "PIC Jogador 9")
        self.assertEqual(data["scorers"][0]["total"], 1)
        self.assertEqual(data["assists"][0]["player"], "PIC Jogador 10")
        self.assertEqual(data["discipline"], [])

    def test_cancelled_events_do_not_change_statistics(self):
        event = services.record_event(
            self.match,
            event_type=EventType.objects.get(code="goal"),
            team=self.home,
            period=1,
            minute=12,
            recorded_by=self.official,
            participants={
                self._role("scorer"): self.lineup_of(self.home, 9),
            },
        )
        services.cancel_event(
            event, reason="Offside", canceled_by=self.official
        )
        data = self.client.get(
            reverse("matches_api:statistics"),
            {"championship": str(self.championship.pk)},
        ).json()
        self.assertEqual(data["scorers"], [])

    def test_match_and_statistics_routes_are_in_openapi_schema(self):
        schema = self.client.get("/api/schema/?format=json").json()
        self.assertIn("/api/v1/matches/", schema["paths"])
        self.assertIn("/api/v1/matches/events/", schema["paths"])
        self.assertIn("/api/v1/matches/statistics/", schema["paths"])

    def _role(self, code):
        from apps.matches.models import EventRole

        return EventRole.objects.get(code=code)
