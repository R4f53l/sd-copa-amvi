import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import translation

LOCMEM = "django.core.mail.backends.locmem.EmailBackend"


@override_settings(EMAIL_BACKEND=LOCMEM)
class PasswordResetFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="mesario-teste",
            email="mesario@example.com",
            password="senha-antiga-123",
        )

    def request_reset(self, language):
        with translation.override(language):
            return self.client.post(
                reverse("accounts:password_reset"),
                {"email": self.user.email},
                HTTP_ACCEPT_LANGUAGE=language,
                follow=True,
            )

    def test_reset_e_mail_is_sent_in_portuguese_by_default(self):
        response = self.request_reset("pt-br")

        self.assertContains(response, "E-mail enviado!")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].subject, "[Copa AMVI] Redefinição de senha"
        )
        self.assertIn("Clique no link abaixo", mail.outbox[0].body)

    def test_reset_pages_and_e_mail_work_in_english(self):
        response = self.request_reset("en")

        self.assertContains(response, "E-mail sent!")
        self.assertEqual(mail.outbox[0].subject, "[Copa AMVI] Password reset")
        self.assertIn("Click the link below", mail.outbox[0].body)

    def test_link_in_e_mail_lets_the_user_set_a_new_password(self):
        self.request_reset("pt-br")
        link = re.search(r"https?://\S+", mail.outbox[0].body).group(0)
        path = link.split("testserver", 1)[1]

        form_page = self.client.get(path, follow=True)
        self.assertContains(form_page, "Cadastrar nova senha")
        done = self.client.post(
            form_page.redirect_chain[-1][0],
            {
                "new_password1": "Nova-Senha-Forte-2026",
                "new_password2": "Nova-Senha-Forte-2026",
            },
            follow=True,
        )

        self.assertContains(done, "Senha alterada com sucesso!")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Nova-Senha-Forte-2026"))

    def test_development_hint_is_hidden_when_e_mail_is_really_sent(self):
        response = self.request_reset("pt-br")

        self.assertNotContains(response, "Dica de desenvolvimento")
