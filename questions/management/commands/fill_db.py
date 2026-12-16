from datetime import timedelta
from itertools import batched
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from faker import Faker

from core.models import Profile
from questions.models import Answer, AnswerLike, Question, QuestionLike, Tag, VoteValue

BATCH_SIZE = 5000


def insert_batches(model, rows, *, collect_ids=False):
    ids = []
    for batch in batched(rows, BATCH_SIZE):
        created = model.objects.bulk_create(batch)
        if collect_ids:
            ids.extend(obj.pk for obj in created)
    return ids


def votes(model, target_field, target_ids, user_ids, count):
    for index in range(count):
        round_number, target_index = divmod(index, len(target_ids))
        user_index = (target_index + round_number) % len(user_ids)
        yield model(
            **{target_field: target_ids[target_index]},
            user_id=user_ids[user_index],
            value=VoteValue.DISLIKE if index % 5 == 0 else VoteValue.LIKE,
        )


class Command(BaseCommand):
    help = "Добавить тестовые данные к существующей базе."

    def add_arguments(self, parser):
        parser.add_argument("ratio", nargs="?", type=int, default=10)

    @transaction.atomic
    def handle(self, *args, **options):
        ratio = options["ratio"]
        if ratio < 2:
            raise CommandError(
                "Укажите ratio не меньше 2: одного пользователя не хватит для 200 уникальных голосов."
            )

        fake = Faker("ru_RU")
        seed = uuid4().hex[:12]
        start = timezone.now() - timedelta(days=30)
        user_model = get_user_model()
        user_ids = insert_batches(
            user_model,
            (
                user_model(
                    username=f"demo-{seed}-{number}",
                    email=f"demo-{seed}-{number}@example.invalid",
                    first_name=fake.first_name(),
                    last_name=fake.last_name(),
                    password=make_password(None),
                )
                for number in range(ratio)
            ),
            collect_ids=True,
        )
        insert_batches(
            Profile,
            (
                Profile(user_id=user_id, nickname=fake.first_name())
                for user_id in user_ids
            ),
        )
        words = fake.words(nb=ratio)
        tag_ids = insert_batches(
            Tag,
            (
                Tag(
                    name=f"{word[:20]} {seed} {number}",
                    slug=f"{slugify(word[:20], allow_unicode=True)}-{seed}-{number}",
                )
                for number, word in enumerate(words)
            ),
            collect_ids=True,
        )
        question_ids = insert_batches(
            Question,
            (
                Question(
                    title=fake.sentence(nb_words=7)[:120],
                    text=fake.paragraph(nb_sentences=3),
                    author_id=fake.random.choice(user_ids),
                    created_at=start + timedelta(seconds=index % 604800),
                )
                for index in range(ratio * 10)
            ),
            collect_ids=True,
        )
        question_tag = Question.tags.through
        insert_batches(
            question_tag,
            (
                question_tag(question_id=question_id, tag_id=tag_id)
                for question_id in question_ids
                for tag_id in fake.random.sample(tag_ids, min(3, ratio))
            ),
        )
        self.stdout.write(f"Создано вопросов: {len(question_ids)}")
        answer_ids = insert_batches(
            Answer,
            (
                Answer(
                    question_id=question_ids[index % len(question_ids)],
                    author_id=fake.random.choice(user_ids),
                    text=fake.sentence(nb_words=10),
                    created_at=start + timedelta(days=8, seconds=index % 604800),
                    is_correct=index < len(question_ids) and index % 4 == 0,
                )
                for index in range(ratio * 100)
            ),
            collect_ids=True,
        )
        self.stdout.write(f"Создано ответов: {len(answer_ids)}")
        question_votes = min(ratio * 100, len(question_ids) * ratio)
        answer_votes = ratio * 200 - question_votes
        insert_batches(
            QuestionLike,
            votes(QuestionLike, "question_id", question_ids, user_ids, question_votes),
        )
        insert_batches(
            AnswerLike,
            votes(AnswerLike, "answer_id", answer_ids, user_ids, answer_votes),
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Пользователи: {ratio}; теги: {ratio}; вопросы: {len(question_ids)}; "
                f"ответы: {len(answer_ids)}; голоса: {question_votes + answer_votes}."
            )
        )
