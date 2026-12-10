from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse

from .pagination import paginate


class QuestionListTemplateTests(SimpleTestCase):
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


class PaginationTests(SimpleTestCase):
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
                first_ids = {question["id"] for question in first_page}
                second_ids = {question["id"] for question in second_page}
                self.assertTrue(second_ids)
                self.assertTrue(first_ids.isdisjoint(second_ids))
                self.assertContains(second, 'href="?page=1&amp;q=html"')
                self.assertContains(
                    second, '<span class="page-link" aria-current="page">2</span>', html=True
                )

    def test_question_answers_have_their_own_pagination(self):
        path = reverse("questions:detail", kwargs={"question_id": 35})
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
        response = self.client.get(
            reverse("questions:tag", kwargs={"tag": "missing"}), {"page": 2}
        )
        self.assertEqual(response.context["questions"].number, 1)
        self.assertContains(response, "Вопросов пока нет.")
        self.assertNotContains(response, 'aria-label="Страницы вопросов"')
