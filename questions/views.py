from django.shortcuts import get_object_or_404, render

from .models import Question, Tag
from .pagination import paginate

QUESTIONS_PER_PAGE = 20
ANSWERS_PER_PAGE = 30


def render_list(request, template, title, questions):
    return render(request, template, {
        "page_title": title,
        "questions": paginate(questions, request, per_page=QUESTIONS_PER_PAGE),
    })


def index(request):
    return render_list(request, "questions/index.html", "Новые вопросы", Question.objects.new())


def hot(request):
    return render_list(request, "questions/hot.html", "Популярные вопросы", Question.objects.popular())


def by_tag(request, tag):
    tag = get_object_or_404(Tag, slug=tag)
    return render_list(request, "questions/tag.html", f"Вопросы по тегу «{tag.name}»", Question.objects.by_tag(tag.slug))


def detail(request, question_id):
    question = get_object_or_404(Question.objects.with_list_data(), pk=question_id)
    answers = paginate(question.answers.popular(), request, per_page=ANSWERS_PER_PAGE)
    return render(request, "questions/detail.html", {
        "page_title": question.title, "question": question, "answers": answers,
    })


def ask(request):
    return render(request, "questions/ask.html")
