from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.csrf import csrf_failure as django_csrf_failure
from django.views.decorators.http import require_http_methods

from .forms import LoginForm, ProfileForm, SignupForm
from .models import Profile


class Login(LoginView):
    template_name = "core/login.html"
    authentication_form = LoginForm


class Logout(LogoutView):
    next_page = "questions:index"


@require_http_methods(["GET", "HEAD", "POST"])
def signup(request):
    form = SignupForm(request.POST, request.FILES) if request.method == "POST" else SignupForm()
    if request.method == "POST" and form.is_valid():
        auth_login(request, form.save())
        return redirect("questions:index")
    return render(request, "core/signup.html", {"form": form})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def profile(request):
    instance = getattr(request.user, "profile", None) or Profile(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, user=request.user, instance=instance)
        if form.is_valid():
            form.save()
            return redirect("core:profile")
    else:
        form = ProfileForm(user=request.user, instance=instance)
    return render(request, "core/profile.html", {"form": form})


def csrf_failure(request, reason=""):
    match = request.resolver_match
    if request.headers.get("Accept") == "application/json" or (
        match and match.namespace == "questions" and match.url_name in {
            "question_vote", "answer_vote", "accept_answer",
        }
    ):
        return JsonResponse({"error": "Проверка CSRF не пройдена. Обновите страницу."}, status=403)
    return django_csrf_failure(request, reason=reason)
