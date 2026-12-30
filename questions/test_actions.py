from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import Answer, AnswerLike, Question, VoteValue


class QuestionActionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username="author-actions")
        cls.reader = users.create_user(username="reader-actions")
        cls.question = Question.objects.create(title="Пример вопроса", author=cls.author)
        cls.answer = Answer.objects.create(question=cls.question, author=cls.reader, text="Первый ответ")

    def test_question_form_validates_tags_and_creates_question(self):
        url = reverse("questions:ask")
        self.assertRedirects(self.client.get(url), "/login/?next=/ask/")
        self.client.force_login(self.reader)
        data = {"title": "Новый вопрос", "text": "Подробности"}
        bad = self.client.post(url, {**data, "tags": "HTML, CSS, JS, Django"})
        self.assertIn("tags", bad.context["form"].errors)
        self.assertContains(bad, data["title"])

        response = self.client.post(url, {**data, "tags": "HTML, Django"})
        question = Question.objects.get(title=data["title"])
        self.assertRedirects(response, question.get_absolute_url())
        self.assertEqual(question.author, self.reader)
        self.assertEqual(set(question.tags.values_list("slug", flat=True)), {"html", "django"})

    def test_answer_redirects_to_correct_page_with_anchor(self):
        path = self.question.get_absolute_url()
        self.assertRedirects(self.client.post(path, {"text": "Ответ"}), f"/login/?next={path}")
        answers = Answer.objects.bulk_create(
            Answer(question=self.question, author=self.author, text=f"Ответ {number}")
            for number in range(29)
        )
        AnswerLike.objects.bulk_create(
            AnswerLike(answer=answer, user=self.author, value=VoteValue.LIKE)
            for answer in [self.answer, *answers]
        )
        self.client.force_login(self.reader)
        bad = self.client.post(path, {"text": " "})
        self.assertIn("text", bad.context["form"].errors)
        response = self.client.post(path, {"text": "Новый ответ"})
        answer = Answer.objects.get(text="Новый ответ")
        self.assertEqual(answer.author, self.reader)
        self.assertRedirects(response, f"{path}?page=2#answer-{answer.pk}")
        self.assertContains(self.client.get(f"{path}?page=2"), f'id="answer-{answer.pk}"')

    def test_voting_requires_login_post_and_csrf(self):
        url = reverse("questions:question_vote", args=[self.question.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"value": 1}).status_code, 401)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.reader)
        failed = client.post(url, {"value": 1})
        self.assertEqual(failed.status_code, 403)
        self.assertIn("error", failed.json())
        client.get(self.question.get_absolute_url())
        token = client.cookies["csrftoken"].value
        response = client.post(url, {"value": 1}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.json(), {"score": 1, "vote": 1})

    def test_votes_change_without_duplicates_and_can_be_cleared(self):
        self.client.force_login(self.reader)
        for name, target in (("question_vote", self.question), ("answer_vote", self.answer)):
            with self.subTest(name=name):
                url = reverse(f"questions:{name}", args=[target.pk])
                self.assertEqual(self.client.post(url, {"value": 8}).status_code, 400)
                for value in (1, 1, -1, 0):
                    result = self.client.post(url, {"value": value})
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(result.json(), {"score": value, "vote": value})
                    self.assertEqual(target.likes.count(), int(value != 0))

    def test_only_question_author_can_mark_a_related_answer(self):
        url = reverse("questions:accept_answer", args=[self.question.pk])
        second = Answer.objects.create(question=self.question, author=self.author, text="Ещё ответ")
        other = Question.objects.create(title="Другой вопрос", author=self.author)
        unrelated = Answer.objects.create(question=other, author=self.reader, text="Другой ответ")
        guest_page = self.client.get(self.question.get_absolute_url())
        self.assertContains(guest_page, "Войдите, чтобы голосовать")
        self.assertNotContains(guest_page, "data-accept-form")
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(url, {"answer_id": self.answer.pk}).status_code, 403)
        self.assertNotContains(self.client.get(self.question.get_absolute_url()), "data-accept-form")
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.question.get_absolute_url()), "data-accept-form")
        self.assertEqual(self.client.post(url, {"answer_id": unrelated.pk}).status_code, 400)
        for pk in (self.answer.pk, second.pk, second.pk, 0):
            response = self.client.post(url, {"answer_id": pk})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"answer_id": pk})
            marked = list(self.question.answers.filter(is_correct=True).values_list("pk", flat=True))
            self.assertEqual(marked, [pk] if pk else [])
