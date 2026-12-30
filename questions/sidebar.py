from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count, Max
from django.utils import timezone

from .models import Answer, AnswerLike, Question, QuestionLike, Tag, vote_score

POPULAR_TAGS_KEY = "sidebar:popular-tags"
BEST_MEMBERS_KEY = "sidebar:best-members"
SIDEBAR_LIMIT = 10


def load_popular_tags():
    cutoff = timezone.now() - relativedelta(months=3)
    return list(
        Tag.objects.filter(questions__created_at__gte=cutoff)
        .annotate(question_count=Count("questions"))
        .order_by("-question_count", "name")[:SIDEBAR_LIMIT]
    )


def load_best_members():
    cutoff = timezone.now() - timedelta(days=7)
    scores = {}
    for model, likes, field in (
        (Question, QuestionLike, "question_id"),
        (Answer, AnswerLike, "answer_id"),
    ):
        leaders = (
            model.objects.filter(created_at__gte=cutoff)
            .values("author_id")
            .annotate(best_score=Max(vote_score(likes.objects, field)))
            .order_by("-best_score", "author_id")
            .values_list("author_id", "best_score")[:SIDEBAR_LIMIT]
        )
        for author_id, score in leaders:
            scores[author_id] = max(score, scores.get(author_id, score))

    author_ids = sorted(scores, key=lambda author_id: (-scores[author_id], author_id))[:SIDEBAR_LIMIT]
    users = get_user_model().objects.select_related("profile").in_bulk(author_ids)
    return [
        getattr(getattr(users[author_id], "profile", None), "nickname", "") or users[author_id].username
        for author_id in author_ids if author_id in users
    ]


def sidebar_data():
    return {
        "popular_tags": cache.get_or_set(POPULAR_TAGS_KEY, load_popular_tags),
        "best_members": cache.get_or_set(BEST_MEMBERS_KEY, load_best_members),
    }
