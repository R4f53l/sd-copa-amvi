from unittest import mock

from django.db.utils import OperationalError
from django.test import TestCase, override_settings


class HealthCheckTests(TestCase):
    def test_reports_ok_when_database_is_reachable(self):
        response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": True})

    def test_reports_503_when_database_fails(self):
        with (
            mock.patch(
                "config.health.connection.cursor",
                side_effect=OperationalError,
            ),
            self.assertLogs("config.health", level="ERROR"),
        ):
            response = self.client.get("/healthz/")

        self.assertEqual(response.status_code, 503)

    @override_settings(
        SECURE_SSL_REDIRECT=True, SECURE_REDIRECT_EXEMPT=[r"^healthz/$"]
    )
    def test_is_not_redirected_to_https(self):
        self.assertEqual(self.client.get("/healthz/").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 301)
