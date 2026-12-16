import re

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db import models
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone


def vote_score(votes, target_field):
    totals = (
        votes.filter(**{target_field: models.OuterRef("pk")})
        .values(target_field)
        .annotate(total=models.Sum("value"))
        .values("total")
    )
    return Coalesce(models.Subquery(totals), 0, output_field=models.BigIntegerField())


def current_vote(votes, target_field, user):
    if not user.is_authenticated:
        return models.Value(0)
    value = votes.filter(user=user, **{target_field: models.OuterRef("pk")}).values("value")
    return Coalesce(models.Subquery(value), 0, output_field=models.IntegerField())


QUESTION_SEARCH_VECTOR = SearchVector("title", "text", config="russian")


class QuestionQuerySet(models.QuerySet):
    def with_user_vote(self, user):
        return self.annotate(vote=current_vote(QuestionLike.objects, "question_id", user))

    def with_list_data(self):
        answer_counts = (
            Answer.objects.filter(question_id=models.OuterRef("pk"))
            .values("question_id")
            .annotate(total=models.Count("pk"))
            .values("total")
        )
        return (
            self.select_related("author__profile")
            .prefetch_related("tags")
            .annotate(
                score=vote_score(QuestionLike.objects, "question_id"),
                answer_count=Coalesce(models.Subquery(answer_counts), 0),
            )
        )

    def search(self, text, *, prefix=False):
        if prefix:
            words = re.findall(r"[^\W_]+", text)
            if not words:
                return self.none()
            query = SearchQuery(" & ".join(f"{word}:*" for word in words), config="russian", search_type="raw")
        else:
            query = SearchQuery(text, config="russian", search_type="websearch")
        return (
            self.alias(search_vector=QUESTION_SEARCH_VECTOR)
            .filter(search_vector=query)
            .annotate(search_rank=SearchRank(QUESTION_SEARCH_VECTOR, query))
            .order_by("-search_rank", "-created_at", "-pk")
        )

    def new(self):
        return self.with_list_data().order_by("-created_at", "-pk")

    def popular(self):
        return self.with_list_data().order_by("-score", "-created_at", "-pk")

    def by_tag(self, slug):
        return self.filter(tags__slug=slug).popular()


class AnswerQuerySet(models.QuerySet):
    def with_score(self):
        return self.annotate(score=vote_score(AnswerLike.objects, "answer_id"))

    def with_user_vote(self, user):
        return self.annotate(vote=current_vote(AnswerLike.objects, "answer_id", user))

    def popular(self):
        return (
            self.select_related("author__profile")
            .with_score()
            .order_by("-score", "-created_at", "-pk")
        )


class TagQuerySet(models.QuerySet):
    def popular(self):
        return (
            self.filter(questions__isnull=False)
            .annotate(question_count=models.Count("questions"))
            .order_by("-question_count", "name")
        )


class Tag(models.Model):
    name = models.CharField("название", max_length=50, unique=True)
    slug = models.SlugField(
        "адрес тега", max_length=50, allow_unicode=True, unique=True
    )

    objects = TagQuerySet.as_manager()

    class Meta:
        verbose_name = "тег"
        verbose_name_plural = "теги"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("questions:tag", args=[self.slug])


class Question(models.Model):
    title = models.CharField("заголовок", max_length=120)
    text = models.TextField("текст")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="автор",
    )
    created_at = models.DateTimeField("дата создания", default=timezone.now)
    tags = models.ManyToManyField(
        Tag, related_name="questions", verbose_name="теги", blank=True
    )

    objects = QuestionQuerySet.as_manager()

    class Meta:
        verbose_name = "вопрос"
        verbose_name_plural = "вопросы"
        indexes = [
            models.Index(fields=["-created_at", "-id"], name="question_newest_idx"),
            GinIndex(QUESTION_SEARCH_VECTOR, name="question_search_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("questions:detail", args=[self.pk])


class Answer(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="вопрос",
    )
    text = models.TextField("текст")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="автор",
    )
    created_at = models.DateTimeField("дата создания", default=timezone.now)
    is_correct = models.BooleanField("правильный ответ", default=False)

    objects = AnswerQuerySet.as_manager()

    class Meta:
        verbose_name = "ответ"
        verbose_name_plural = "ответы"
        constraints = [
            models.UniqueConstraint(
                fields=["question"],
                condition=models.Q(is_correct=True),
                name="one_correct_answer_per_question",
            ),
        ]

    def __str__(self):
        return self.text[:60]

    def page_number(self, per_page):
        score = self.likes.aggregate(total=models.Sum("value", default=0))["total"]
        preceding = self.question.answers.with_score().filter(
            models.Q(score__gt=score)
            | models.Q(score=score, created_at__gt=self.created_at)
            | models.Q(score=score, created_at=self.created_at, pk__gt=self.pk)
        ).count()
        return preceding // per_page + 1


class VoteValue(models.IntegerChoices):
    DISLIKE = -1, "дизлайк"
    LIKE = 1, "лайк"


class QuestionLike(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="likes", verbose_name="вопрос"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="question_likes",
        verbose_name="пользователь",
    )
    value = models.SmallIntegerField("оценка", choices=VoteValue.choices)

    class Meta:
        verbose_name = "оценка вопроса"
        verbose_name_plural = "оценки вопросов"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question"], name="unique_question_vote"
            ),
            models.CheckConstraint(
                condition=models.Q(value__in=VoteValue.values),
                name="valid_question_vote",
            ),
        ]


class AnswerLike(models.Model):
    answer = models.ForeignKey(
        Answer, on_delete=models.CASCADE, related_name="likes", verbose_name="ответ"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="answer_likes",
        verbose_name="пользователь",
    )
    value = models.SmallIntegerField("оценка", choices=VoteValue.choices)

    class Meta:
        verbose_name = "оценка ответа"
        verbose_name_plural = "оценки ответов"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "answer"], name="unique_answer_vote"
            ),
            models.CheckConstraint(
                condition=models.Q(value__in=VoteValue.values),
                name="valid_answer_vote",
            ),
        ]
