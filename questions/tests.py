from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.test import RequestFactory, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from core.models import Profile

from .models import Answer, AnswerLike, Question, QuestionLike, Tag, VoteValue
from .pagination import paginate


class QuestionListTemplateTests(TestCase):
    def setUp(self):
        Tag.objects.create(name="HTML", slug="html")

    def test_each_list_renders_its_page_template_and_shared_list(self):
        pages = (
            ("index", {}, "index.html"),
            ("hot", {}, "hot.html"),
            ("tag", {"tag": "html"}, "tag.html"),
        )
        for route, kwargs, template in pages:
            with self.subTest(route=route):
                response = self.client.get(reverse(f"questions:{route}", kwargs=kwargs))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, f"questions/{template}")
                self.assertTemplateUsed(response, "questions/question_list.html")
                for list_route, label in (("index", "Новые"), ("hot", "Популярные")):
                    url = reverse(f"questions:{list_route}")
                    current = "page" if route == list_route else "false"
                    self.assertContains(
                        response,
                        f'<a href="{url}" aria-current="{current}">{label}</a>',
                        html=True,
                    )


class PaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        author = get_user_model().objects.create_user(username="author")
        questions = Question.objects.bulk_create(
            Question(title=f"Вопрос {number}", author=author) for number in range(22)
        )
        tag = Tag.objects.create(name="HTML", slug="html")
        tag.questions.add(*questions)
        cls.question = questions[0]
        Answer.objects.bulk_create(
            Answer(question=cls.question, author=author, text=f"Ответ {number}")
            for number in range(31)
        )

    def test_paginate_defaults_to_first_page_for_missing_or_invalid_number(self):
        requests = RequestFactory()
        for number in (None, "", "abc", "1.5", "0", "-1", "99"):
            with self.subTest(number=number):
                query = {} if number is None else {"page": number}
                page = paginate(list(range(15)), requests.get("/", query))
                self.assertEqual(page.number, 1)
                self.assertEqual(list(page), list(range(10)))

    def test_question_lists_render_second_page_and_keep_query_parameters(self):
        paths = (
            reverse("questions:index"),
            reverse("questions:hot"),
            reverse("questions:tag", kwargs={"tag": "html"}),
        )
        for path in paths:
            with self.subTest(path=path):
                first = self.client.get(path)
                second = self.client.get(path, {"page": 2, "q": "html"})
                first_page = first.context["questions"]
                second_page = second.context["questions"]
                self.assertEqual(len(first_page), 20)
                self.assertEqual(second_page.number, 2)
                self.assertTrue(second_page.has_previous())
                first_ids = {question.pk for question in first_page}
                second_ids = {question.pk for question in second_page}
                self.assertTrue(second_ids)
                self.assertTrue(first_ids.isdisjoint(second_ids))
                self.assertContains(second, 'href="?page=1&amp;q=html"')
                self.assertContains(
                    second,
                    '<span class="page-link" aria-current="page">2</span>',
                    html=True,
                )

    def test_question_answers_have_their_own_pagination(self):
        path = self.question.get_absolute_url()
        first = self.client.get(path)
        second = self.client.get(path, {"page": 2})
        self.assertEqual(len(first.context["answers"]), 30)
        self.assertEqual(len(second.context["answers"]), 1)
        self.assertContains(first, 'href="?page=2#answers"')
        self.assertContains(second, 'href="?page=1#answers"')
        self.assertContains(
            second, '<a class="small" href="#answers">Ответы: 31</a>', html=True
        )

    def test_empty_tag_omits_pagination(self):
        Tag.objects.create(name="Пустой тег", slug="empty")
        response = self.client.get(
            reverse("questions:tag", kwargs={"tag": "empty"}), {"page": 2}
        )
        self.assertEqual(response.context["questions"].number, 1)
        self.assertContains(response, "Вопросов пока нет.")
        self.assertNotContains(response, 'aria-label="Страницы вопросов"')

    def test_unknown_question_or_tag_returns_404(self):
        for path in ("/question/999999/", "/question/not-a-number/", "/tag/missing/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_queries_do_not_increase_with_more_items_per_page(self):
        for path in ("/", "/hot/", "/tag/html/", self.question.get_absolute_url()):
            counts = []
            for number in (1, 2):
                with CaptureQueriesContext(connection) as queries:
                    response = self.client.get(path, {"page": number})
                self.assertEqual(response.status_code, 200)
                counts.append(len(queries))
            with self.subTest(path=path):
                self.assertEqual(counts[0], counts[1])


class FillDatabaseTests(TestCase):
    def test_command_appends_the_exact_counts_on_repeated_runs(self):
        user_model = get_user_model()
        user_model.objects.create_user(username="existing")
        for runs in (1, 2):
            call_command("fill_db", 2, stdout=StringIO())
            self.assertEqual(user_model.objects.count(), 1 + 2 * runs)
            self.assertEqual(Profile.objects.count(), 2 * runs)
            self.assertEqual(Tag.objects.count(), 2 * runs)
            self.assertEqual(Question.objects.count(), 20 * runs)
            self.assertEqual(Answer.objects.count(), 200 * runs)
            self.assertEqual(QuestionLike.objects.count() + AnswerLike.objects.count(), 400 * runs)


class QuestionModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username="author")
        cls.voter = users.create_user(username="voter")
        Profile.objects.create(user=cls.author, nickname="Автор")
        cls.question = Question.objects.create(
            title="Первый вопрос", text="Текст", author=cls.author
        )
        cls.answer = Answer.objects.create(
            question=cls.question,
            text="Первый ответ",
            author=cls.author,
            is_correct=True,
        )

    def test_vote_constraints_on_both_models(self):
        for model, target in (
            (QuestionLike, {"question": self.question}),
            (AnswerLike, {"answer": self.answer}),
        ):
            with self.subTest(model=model.__name__):
                vote = model.objects.create(
                    user=self.voter, value=VoteValue.LIKE, **target
                )
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.create(
                        user=self.voter, value=VoteValue.DISLIKE, **target
                    )
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.filter(pk=vote.pk).update(value=0)

    def test_only_one_profile_and_one_correct_answer(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Profile.objects.create(user=self.author)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Answer.objects.create(
                question=self.question,
                text="Другой правильный ответ",
                author=self.author,
                is_correct=True,
            )
        Answer.objects.create(
            question=self.question, text="Обычный ответ", author=self.author
        )

    def test_question_lists_sort_and_count_votes_with_tags(self):
        newer = Question.objects.create(
            title="Новый вопрос", text="Текст", author=self.voter
        )
        html = Tag.objects.create(name="HTML", slug="html")
        css = Tag.objects.create(name="CSS", slug="css")
        self.question.tags.add(html, css)
        QuestionLike.objects.create(
            question=self.question, user=self.voter, value=VoteValue.LIKE
        )
        QuestionLike.objects.create(
            question=newer, user=self.author, value=VoteValue.DISLIKE
        )

        self.assertEqual(list(Question.objects.new()), [newer, self.question])
        self.assertEqual(list(Question.objects.popular()), [self.question, newer])
        with self.assertNumQueries(2):
            (tagged,) = Question.objects.by_tag("html")
            self.assertEqual(tagged.score, 1)
            self.assertEqual(tagged.author.profile.nickname, "Автор")
            self.assertEqual({tag.slug for tag in tagged.tags.all()}, {"html", "css"})
        self.assertEqual(
            self.question.get_absolute_url(),
            reverse("questions:detail", args=[self.question.pk]),
        )

    def test_answer_rating_is_computed_from_votes(self):
        newer = Answer.objects.create(
            question=self.question, text="Новый ответ", author=self.voter
        )
        AnswerLike.objects.create(
            answer=self.answer, user=self.voter, value=VoteValue.LIKE
        )
        AnswerLike.objects.create(
            answer=newer, user=self.author, value=VoteValue.DISLIKE
        )

        self.assertEqual(
            [(answer.pk, answer.score) for answer in self.question.answers.popular()],
            [(self.answer.pk, 1), (newer.pk, -1)],
        )
