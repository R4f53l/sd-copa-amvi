from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    def test_homepage_is_the_public_landing_page(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "home.html")
