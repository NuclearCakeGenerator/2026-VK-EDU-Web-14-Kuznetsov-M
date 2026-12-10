from django.http import Http404
from django.shortcuts import render

from .data import QUESTIONS


def index(request):
    questions = sorted(
        QUESTIONS, key=lambda question: question["created_at"], reverse=True
    )
    return render(
        request,
        "questions/index.html",
        {
            "page_title": "Новые вопросы",
            "questions": questions,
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
        "questions/index.html",
        {
            "page_title": "Популярные вопросы",
            "questions": questions,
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
        "questions/index.html",
        {
            "page_title": f"Вопросы по тегу «{tag}»",
            "questions": questions,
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
            "answers": answers,
        },
    )


def ask(request):
    return render(request, "questions/ask.html")
