from django.test import SimpleTestCase
from django.urls import reverse


class QuestionListTemplateTests(SimpleTestCase):
    def test_each_list_renders_its_page_template_and_shared_list(self):
        pages = (
            ("index", {}, "index.html", 1),
            ("hot", {}, "hot.html", 1),
            ("tag", {"tag": "html"}, "tag.html", 0),
        )
        for route, kwargs, template, active_links in pages:
            with self.subTest(route=route):
                response = self.client.get(reverse(f"questions:{route}", kwargs=kwargs))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, f"questions/{template}")
                self.assertTemplateUsed(response, "questions/question_list.html")
                self.assertContains(response, 'aria-current="page"', count=active_links)
