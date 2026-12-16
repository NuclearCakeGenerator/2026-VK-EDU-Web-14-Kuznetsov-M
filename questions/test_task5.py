from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Answer, AnswerLike, Question, Tag
from .sidebar import load_best_members, load_popular_tags
from .tasks import email_answer


class TaskFiveTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username="author", email="author@example.test")
        cls.reader = users.create_user(username="reader")
        cls.question = Question.objects.create(
            author=cls.author, title="Настройка контейнера", text="Сетевое окружение PostgreSQL",
        )

    def test_search_finds_title_and_body(self):
        for term in ("контейнер", "postgr"):
            response = self.client.get(reverse("questions:search_suggestions"), {"q": term})
            self.assertEqual(response.json()["results"], [
                {"title": self.question.title, "url": self.question.get_absolute_url()},
            ])
        self.assertContains(self.client.get(reverse("questions:search"), {"q": "PostgreSQL"}), self.question.title)

    def test_sidebar_excludes_old_data_and_ranks_answer_author(self):
        old = Question.objects.create(
            author=self.author, title="Старый вопрос", created_at=timezone.now() - timedelta(days=110),
        )
        recent_tag = Tag.objects.create(name="Новый", slug="new")
        old_tag = Tag.objects.create(name="Старый", slug="old")
        self.question.tags.add(recent_tag)
        old.tags.add(old_tag)
        answer = Answer.objects.create(author=self.reader, question=self.question, text="Ответ")
        AnswerLike.objects.create(answer=answer, user=self.author, value=1)

        self.assertEqual(load_popular_tags(), [recent_tag])
        self.assertEqual(load_best_members(), ["reader", "author"])
        self.assertContains(self.client.get("/"), "<li>reader</li>", html=True)

    @override_settings(CENTRIFUGO_API_URL="http://centrifugo:8000", EMAIL_HOST="maildev")
    def test_new_answer_queues_tasks_after_commit_and_renders_fragment(self):
        self.client.force_login(self.reader)
        with (
            patch("questions.views.publish_answer.delay") as publish,
            patch("questions.views.email_answer.delay") as email,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.client.post(self.question.get_absolute_url(), {"text": "Новый ответ"})

        answer = self.question.answers.get()
        publish.assert_called_once_with(self.question.pk, answer.pk)
        email.assert_called_once_with(answer.pk)
        response = self.client.get(reverse("questions:answers_fragment", args=[self.question.pk]))
        self.assertContains(response, f'id="answer-{answer.pk}"')
        self.assertNotContains(response, "Ответов пока нет.")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_email_goes_to_question_author(self):
        answer = Answer.objects.create(author=self.reader, question=self.question, text="Ответ")
        email_answer(answer.pk)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.author.email])
        self.assertIn(self.question.get_absolute_url(), mail.outbox[0].body)
