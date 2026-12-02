from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class AuthenticatedAccountPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="widz",
            password="haslo-testowe",
        )
        self.client.force_login(self.user)

    def test_logged_in_user_is_redirected_from_login(self):
        response = self.client.get("/konto/logowanie/")

        self.assertRedirects(response, "/")

    def test_logged_in_user_is_redirected_from_register(self):
        response = self.client.get("/konto/rejestracja/")

        self.assertRedirects(response, "/")

    def test_logout_post_redirects_to_login_with_message(self):
        response = self.client.post("/konto/wylogowanie/", follow=True)

        self.assertRedirects(response, "/konto/logowanie/")
        self.assertContains(response, "Zostałeś wylogowany.")

    def test_logout_get_is_rejected(self):
        response = self.client.get("/konto/wylogowanie/")

        self.assertEqual(response.status_code, 405)
