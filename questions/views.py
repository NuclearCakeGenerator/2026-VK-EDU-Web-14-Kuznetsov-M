from functools import wraps

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import AnswerForm, CorrectAnswerForm, QuestionForm, VoteForm
from .models import Answer, Question, Tag
from .pagination import paginate

QUESTIONS_PER_PAGE = 20
ANSWERS_PER_PAGE = 30


def render_list(request, template, title, questions):
    return render(request, template, {
        "page_title": title,
        "questions": paginate(questions.with_user_vote(request.user), request, per_page=QUESTIONS_PER_PAGE),
    })


def index(request):
    return render_list(request, "questions/index.html", "Новые вопросы", Question.objects.new())


def hot(request):
    return render_list(request, "questions/hot.html", "Популярные вопросы", Question.objects.popular())


def by_tag(request, tag):
    tag = get_object_or_404(Tag, slug=tag)
    return render_list(request, "questions/tag.html", f"Вопросы по тегу «{tag.name}»", Question.objects.by_tag(tag.slug))


def render_detail(request, question, form=None):
    answers = question.answers.popular().with_user_vote(request.user)
    return render(request, "questions/detail.html", {
        "page_title": question.title,
        "question": question,
        "answers": paginate(answers, request, per_page=ANSWERS_PER_PAGE),
        "form": form,
    })


@require_http_methods(["GET", "HEAD", "POST"])
def detail(request, question_id):
    question = get_object_or_404(
        Question.objects.with_list_data().with_user_vote(request.user), pk=question_id,
    )
    if request.method == "POST":
        return add_answer(request, question)
    form = AnswerForm(author=request.user, question=question) if request.user.is_authenticated else None
    return render_detail(request, question, form)


@login_required
def add_answer(request, question):
    form = AnswerForm(request.POST, author=request.user, question=question)
    if form.is_valid():
        answer = form.save()
        page = answer.page_number(ANSWERS_PER_PAGE)
        return redirect(f"{question.get_absolute_url()}?page={page}#answer-{answer.pk}")
    return render_detail(request, question, form)


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def ask(request):
    form = QuestionForm(request.POST if request.method == "POST" else None, author=request.user)
    if request.method == "POST" and form.is_valid():
        return redirect(form.save())
    return render(request, "questions/ask.html", {"form": form})


def ajax_post(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.method != "POST":
            return JsonResponse({"error": "Используйте POST."}, status=405, headers={"Allow": "POST"})
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Войдите, чтобы продолжить."}, status=401)
        return view(request, *args, **kwargs)

    return wrapped


def submit_ajax(form):
    if not form.is_valid():
        errors = form.errors.get_json_data()
        message = next(iter(errors.values()))[0]["message"]
        return JsonResponse({"error": message, "errors": errors}, status=400)
    return JsonResponse(form.save())


@transaction.atomic
def cast_vote(request, model, target_id):
    target = model.objects.select_for_update().filter(pk=target_id).first()
    if target is None:
        return JsonResponse({"error": "Запись не найдена."}, status=404)
    return submit_ajax(VoteForm(request.POST, target=target, user=request.user))


@ajax_post
def question_vote(request, question_id):
    return cast_vote(request, Question, question_id)


@ajax_post
def answer_vote(request, answer_id):
    return cast_vote(request, Answer, answer_id)


@ajax_post
@transaction.atomic
def accept_answer(request, question_id):
    question = Question.objects.select_for_update().filter(pk=question_id).first()
    if question is None:
        return JsonResponse({"error": "Вопрос не найден."}, status=404)
    if question.author_id != request.user.pk:
        return JsonResponse({"error": "Отмечать правильный ответ может только автор вопроса."}, status=403)
    return submit_ajax(CorrectAnswerForm(request.POST, question=question))
