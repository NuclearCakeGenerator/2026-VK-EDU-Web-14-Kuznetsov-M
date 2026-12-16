from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from core.models import Profile

from .models import Answer, AnswerLike, Question, QuestionLike, Tag, VoteValue


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.admin_user = users.create_superuser(username="admin-test")
        cls.author = users.create_user(username="author-test")
        cls.profile = Profile.objects.create(user=cls.author, nickname="Автор")
        cls.tag = Tag.objects.create(name="HTML", slug="html")
        cls.question = Question.objects.create(title="Первый вопрос", author=cls.author)
        cls.question.tags.add(cls.tag)
        cls.answer = Answer.objects.create(
            question=cls.question, author=cls.author, text="Первый ответ"
        )
        cls.question_vote = QuestionLike.objects.create(
            question=cls.question, user=cls.admin_user, value=VoteValue.LIKE
        )
        cls.answer_vote = AnswerLike.objects.create(
            answer=cls.answer, user=cls.admin_user, value=VoteValue.DISLIKE
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_model_lists_and_forms_open(self):
        for obj in (
            self.profile, self.tag, self.question, self.answer,
            self.question_vote, self.answer_vote,
        ):
            model_name = obj._meta.label_lower.replace(".", "_")
            with self.subTest(model=model_name):
                for page, args in (
                    ("changelist", []), ("add", []), ("change", [obj.pk])
                ):
                    response = self.client.get(reverse(f"admin:{model_name}_{page}", args=args))
                    self.assertEqual(response.status_code, 200)

    def test_inline_models_and_russian_interface(self):
        user_page = self.client.get(reverse("admin:auth_user_change", args=[self.author.pk]))
        question_page = self.client.get(
            reverse("admin:questions_question_change", args=[self.question.pk])
        )
        self.assertEqual(user_page.context["inline_admin_formsets"][0].opts.model, Profile)
        self.assertEqual(question_page.context["inline_admin_formsets"][0].opts.model, Answer)
        self.assertContains(user_page, 'lang="ru"')
        self.assertContains(question_page, "Первый ответ")
        self.assertContains(
            question_page, reverse("admin:questions_answer_change", args=[self.answer.pk])
        )

    def test_tag_can_be_added_and_edited(self):
        response = self.client.post(
            reverse("admin:questions_tag_add"),
            {"name": "Python", "slug": "python", "_save": "1"},
        )
        self.assertEqual(response.status_code, 302)
        tag = Tag.objects.get(slug="python")
        response = self.client.post(
            reverse("admin:questions_tag_change", args=[tag.pk]),
            {"name": "Python 3", "slug": "python", "_save": "1"},
        )
        self.assertEqual(response.status_code, 302)
        tag.refresh_from_db()
        self.assertEqual(tag.name, "Python 3")

    def test_query_counts_do_not_grow_with_admin_rows(self):
        pages = (
            "core_profile", "questions_question", "questions_answer",
            "questions_questionlike", "questions_answerlike",
        )
        paths = [reverse(f"admin:{page}_changelist") for page in pages]
        paths.append(reverse("admin:questions_question_change", args=[self.question.pk]))

        def query_count(path):
            with CaptureQueriesContext(connection) as queries:
                response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            return len(queries)

        before = {path: query_count(path) for path in paths}
        for number in range(5):
            author = get_user_model().objects.create_user(username=f"user-{number}")
            Profile.objects.create(user=author)
            question = Question.objects.create(title=f"Вопрос {number}", author=author)
            question.tags.add(self.tag)
            answer = Answer.objects.create(
                question=self.question, author=author, text=f"Ответ {number}"
            )
            QuestionLike.objects.create(question=question, user=author, value=VoteValue.LIKE)
            AnswerLike.objects.create(answer=answer, user=author, value=VoteValue.LIKE)

        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(query_count(path), before[path])
