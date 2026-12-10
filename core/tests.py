from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Profile

PASSWORD = "Test-password-42!"


def png_avatar():
    contents = BytesIO()
    Image.new("RGB", (16, 16)).save(contents, "PNG")
    return SimpleUploadedFile("avatar.png", contents.getvalue(), content_type="image/png")


class AccountTests(TestCase):
    def signup_data(self, **overrides):
        return {
            "username": "student",
            "email": "student@example.test",
            "first_name": "Анна",
            "nickname": "Студент",
            "password1": PASSWORD,
            "password2": PASSWORD,
            **overrides,
        }

    def test_registration_validates_password_and_creates_profile(self):
        url = reverse("core:signup")
        weak = self.client.post(url, self.signup_data(password1="123", password2="123"))
        self.assertIn("password2", weak.context["form"].errors)
        self.assertContains(weak, "student@example.test")

        response = self.client.post(url, self.signup_data())
        self.assertRedirects(response, "/")
        user = get_user_model().objects.get(username="student")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertEqual(user.profile.nickname, "Студент")
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_login_preserves_local_next_and_rejects_external_redirects(self):
        get_user_model().objects.create_user(username="student", password=PASSWORD)
        url = reverse("core:login")
        credentials = {"username": "student", "password": PASSWORD}
        login = self.client.post(url, {**credentials, "next": "/hot/?page=2"})
        self.assertRedirects(login, "/hot/?page=2")
        for target in ("https://external.test/", "//external.test/", r"/\external.test/"):
            with self.subTest(target=target):
                response = self.client.post(url, {**credentials, "next": target})
                self.assertRedirects(response, "/")
        failure = self.client.post(url, {"username": "student", "password": "wrong"})
        self.assertTrue(failure.context["form"].non_field_errors())
        self.assertContains(failure, 'value="student"')

    def test_logout_requires_post_and_stays_on_same_local_page(self):
        user = get_user_model().objects.create_user(username="student")
        self.client.force_login(user)
        url = reverse("core:logout")
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertRedirects(self.client.post(url, {"next": "/hot/?page=2"}), "/hot/?page=2")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.client.force_login(user)
        self.assertRedirects(self.client.post(url, {"next": "//external.test/"}), "/")

    def test_profile_requires_login_and_validates_avatar_on_server(self):
        url = reverse("core:profile")
        self.assertRedirects(self.client.get(url), "/login/?next=/profile/")
        user = get_user_model().objects.create_user(username="student", email="old@example.test")
        self.client.force_login(user)
        data = {"email": "new@example.test", "nickname": "Новое имя"}

        for upload in (
            SimpleUploadedFile("avatar.png", b"not an image"),
            SimpleUploadedFile("avatar.png", b"a" * (2 * 1024 * 1024 + 1)),
        ):
            response = self.client.post(url, {**data, "avatar": upload})
            self.assertIn("avatar", response.context["form"].errors)
            self.assertContains(response, "new@example.test")
            self.assertFalse(Profile.objects.filter(user=user).exists())

        with TemporaryDirectory() as root, override_settings(MEDIA_ROOT=root):
            response = self.client.post(url, {**data, "avatar": png_avatar()})
            self.assertRedirects(response, url)
            profile = Profile.objects.get(user=user)
            user.refresh_from_db()
            self.assertEqual(user.email, "new@example.test")
            self.assertRegex(profile.avatar.name, r"^avatars/[0-9a-f]{32}\.png$")
            self.assertTrue((Path(root) / profile.avatar.name).is_file())
            self.assertContains(self.client.get(url), profile.avatar.url)
