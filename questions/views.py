from django.http import Http404
from django.shortcuts import render

from .data import QUESTIONS
from .pagination import paginate

QUESTIONS_PER_PAGE = 10
ANSWERS_PER_PAGE = 15


def index(request):
    questions = sorted(
        QUESTIONS, key=lambda question: question["created_at"], reverse=True
    )
    return render(
        request,
        "questions/index.html",
        {
            "page_title": "Новые вопросы",
            "questions": paginate(questions, request, per_page=QUESTIONS_PER_PAGE),
        },
    )


def hot(request):
    questions = sorted(
        QUESTIONS,
        key=lambda question: (question["score"], question["created_at"]),
        reverse=True,
    )
    return render(
        request,
        "questions/hot.html",
        {
            "page_title": "Популярные вопросы",
            "questions": paginate(questions, request, per_page=QUESTIONS_PER_PAGE),
        },
    )


def by_tag(request, tag):
    tag = tag.casefold()
    questions = [
        question
        for question in QUESTIONS
        if any(label.casefold() == tag for label in question["tags"])
    ]
    questions.sort(
        key=lambda question: (question["score"], question["created_at"]), reverse=True
    )
    return render(
        request,
        "questions/tag.html",
        {
            "page_title": f"Вопросы по тегу «{tag}»",
            "questions": paginate(questions, request, per_page=QUESTIONS_PER_PAGE),
        },
    )


def detail(request, question_id):
    question = next((item for item in QUESTIONS if item["id"] == question_id), None)
    if question is None:
        raise Http404("Вопрос не найден.")

    answers = sorted(
        question["answers"],
        key=lambda answer: (answer["score"], answer["created_at"]),
        reverse=True,
    )
    return render(
        request,
        "questions/detail.html",
        {
            "page_title": question["title"],
            "question": question,
            "answers": paginate(answers, request, per_page=ANSWERS_PER_PAGE),
        },
    )


def ask(request):
    return render(request, "questions/ask.html")
