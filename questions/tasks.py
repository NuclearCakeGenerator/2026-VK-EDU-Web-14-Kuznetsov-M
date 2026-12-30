import json
from urllib.request import Request, urlopen

from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail

from .models import Answer
from .sidebar import BEST_MEMBERS_KEY, POPULAR_TAGS_KEY, load_best_members, load_popular_tags


@shared_task
def refresh_popular_tags():
    cache.set(POPULAR_TAGS_KEY, load_popular_tags())


@shared_task
def refresh_best_members():
    cache.set(BEST_MEMBERS_KEY, load_best_members())


def question_channel(question_id):
    return f"question:{question_id}"


@shared_task
def publish_answer(question_id, answer_id):
    request = Request(
        f"{settings.CENTRIFUGO_API_URL.rstrip('/')}/api/publish",
        data=json.dumps({
            "channel": question_channel(question_id),
            "data": {"answer_id": answer_id},
            "idempotency_key": str(answer_id),
        }).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": settings.CENTRIFUGO_API_KEY},
    )
    with urlopen(request, timeout=5) as response:
        result = json.load(response)
    if "error" in result:
        raise RuntimeError(f"Centrifugo: {result['error']}")


@shared_task
def email_answer(answer_id):
    answer = Answer.objects.select_related("question__author").filter(pk=answer_id).first()
    if answer is None or not answer.question.author.email:
        return
    question = answer.question
    url = f"{settings.SITE_URL}{question.get_absolute_url()}"
    send_mail(
        "Новый ответ на ваш вопрос",
        f"На вопрос «{question.title}» добавили ответ.\n\n{url}",
        settings.DEFAULT_FROM_EMAIL,
        [question.author.email],
    )
