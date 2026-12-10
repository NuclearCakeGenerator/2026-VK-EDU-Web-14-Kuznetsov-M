from django.contrib import admin
from django.db.models import Exists, OuterRef

from .models import Answer, AnswerLike, Question, QuestionLike, Tag


class TagUsageFilter(admin.SimpleListFilter):
    title = "использование"
    parameter_name = "used"

    def lookups(self, request, model_admin):
        return (("yes", "Используется"), ("no", "Не используется"))

    def queryset(self, request, queryset):
        question_tags = Question.tags.through.objects.filter(tag_id=OuterRef("pk"))
        if self.value() == "yes":
            return queryset.filter(Exists(question_tags))
        if self.value() == "no":
            return queryset.filter(~Exists(question_tags))
        return queryset


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    list_filter = (TagUsageFilter,)
    ordering = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class AnswerInline(admin.TabularInline):
    model = Answer
    fields = ("text", "author", "created_at", "is_correct")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "created_at", "tag_names")
    search_fields = ("title", "text", "author__username", "tags__name")
    list_filter = ("created_at",)
    list_select_related = ("author",)
    autocomplete_fields = ("author", "tags")
    ordering = ("-created_at", "-pk")
    show_full_result_count = False
    inlines = (AnswerInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("tags")

    @admin.display(description="Теги")
    def tag_names(self, question):
        return ", ".join(tag.name for tag in question.tags.all())


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ("id", "question", "author", "created_at", "is_correct")
    search_fields = ("text", "question__title", "author__username")
    list_filter = ("is_correct", "created_at")
    list_select_related = ("question", "author")
    autocomplete_fields = ("question", "author")
    show_full_result_count = False


@admin.register(QuestionLike)
class QuestionLikeAdmin(admin.ModelAdmin):
    list_display = ("id", "question", "user", "value")
    search_fields = ("question__title", "user__username")
    list_filter = ("value",)
    list_select_related = ("question", "user")
    autocomplete_fields = ("question", "user")
    show_full_result_count = False


@admin.register(AnswerLike)
class AnswerLikeAdmin(admin.ModelAdmin):
    list_display = ("id", "answer", "user", "value")
    search_fields = ("answer__text", "user__username")
    list_filter = ("value",)
    list_select_related = ("answer", "user")
    autocomplete_fields = ("answer", "user")
    show_full_result_count = False
