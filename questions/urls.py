from django.urls import path

from . import views

app_name = "questions"

urlpatterns = [
    path("", views.index, name="index"),
    path("hot/", views.hot, name="hot"),
    path("tag/<str:tag>/", views.by_tag, name="tag"),
    path("question/<int:question_id>/", views.detail, name="detail"),
    path("question/<int:question_id>/vote/", views.question_vote, name="question_vote"),
    path("answer/<int:answer_id>/vote/", views.answer_vote, name="answer_vote"),
    path("question/<int:question_id>/accept/", views.accept_answer, name="accept_answer"),
    path("ask/", views.ask, name="ask"),
]
