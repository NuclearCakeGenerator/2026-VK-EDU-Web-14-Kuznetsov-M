from django.shortcuts import render


def login(request):
    return render(request, "core/login.html")


def signup(request):
    return render(request, "core/signup.html")


def profile(request):
    profile_data = {
        "username": "anna",
        "email": "anna@example.com",
        "nickname": "Анна",
    }
    return render(request, "core/profile.html", {"profile": profile_data})
