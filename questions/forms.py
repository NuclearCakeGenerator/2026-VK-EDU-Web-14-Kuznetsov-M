from django import forms
from django.db import transaction
from django.db.models import Q, Sum
from django.utils.text import slugify

from core.forms import BootstrapFormMixin

from .models import Answer, Question, Tag, VoteValue


class QuestionForm(BootstrapFormMixin, forms.ModelForm):
    text = forms.CharField(
        label="Текст вопроса", max_length=3000, widget=forms.Textarea(attrs={"rows": 6}),
    )
    tags = forms.CharField(
        label="Теги", required=False, max_length=200,
        help_text="До трёх тегов через запятую, до 50 символов на тег.",
    )

    class Meta:
        model = Question
        fields = ("title", "text")

    def __init__(self, *args, author, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.author = author

    def clean_tags(self):
        raw_tags = self.cleaned_data["tags"]
        if not raw_tags:
            return []
        names = [name.strip() for name in raw_tags.split(",")]
        if len(names) > 3 or any(not name for name in names):
            raise forms.ValidationError("Укажите до трёх непустых тегов через запятую.")
        tags = {}
        for name in names:
            slug = slugify(name, allow_unicode=True)
            if not slug or len(name) > 50 or len(slug) > 50:
                raise forms.ValidationError("Тег должен содержать буквы или цифры и иметь длину до 50 символов.")
            if slug in tags:
                raise forms.ValidationError("Теги не должны повторяться.")
            tags[slug] = name
        return tags.items()

    @transaction.atomic
    def save(self, commit=True):
        return super().save(commit=commit)

    def _save_m2m(self):
        super()._save_m2m()
        tags = []
        for slug, name in self.cleaned_data["tags"]:
            tag = Tag.objects.filter(Q(slug=slug) | Q(name=name)).first()
            if tag is None:
                tag, _ = Tag.objects.get_or_create(slug=slug, defaults={"name": name})
            tags.append(tag)
        self.instance.tags.set(tags)


class AnswerForm(BootstrapFormMixin, forms.ModelForm):
    text = forms.CharField(
        label="Текст ответа", max_length=3000, widget=forms.Textarea(attrs={"rows": 5}),
    )

    class Meta:
        model = Answer
        fields = ("text",)

    def __init__(self, *args, author, question, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.author = author
        self.instance.question = question


class VoteForm(forms.Form):
    value = forms.TypedChoiceField(choices=[*VoteValue.choices, (0, "Снять голос")], coerce=int)

    def __init__(self, *args, target, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.target = target
        self.user = user

    def save(self):
        value = self.cleaned_data["value"]
        if value == 0:
            self.target.likes.filter(user=self.user).delete()
        else:
            self.target.likes.update_or_create(user=self.user, defaults={"value": value})
        score = self.target.likes.aggregate(score=Sum("value", default=0))["score"]
        return {"score": score, "vote": value}


class CorrectAnswerForm(forms.Form):
    answer_id = forms.IntegerField(min_value=0, max_value=2**63 - 1)

    def __init__(self, *args, question, **kwargs):
        super().__init__(*args, **kwargs)
        self.question = question

    def clean_answer_id(self):
        answer_id = self.cleaned_data["answer_id"]
        if answer_id and not self.question.answers.filter(pk=answer_id).exists():
            raise forms.ValidationError("Ответ не найден в этом вопросе.")
        return answer_id

    def save(self):
        answer_id = self.cleaned_data["answer_id"]
        self.question.answers.filter(is_correct=True).exclude(pk=answer_id).update(is_correct=False)
        if answer_id:
            self.question.answers.filter(pk=answer_id).update(is_correct=True)
        return {"answer_id": answer_id}
