from pathlib import Path

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import FileExtensionValidator
from django.db import transaction

from .models import Profile


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class AvatarField(forms.ImageField):
    default_validators = [FileExtensionValidator(["png", "jpg", "jpeg", "webp"])]
    allowed_extensions = {
        "PNG": {".png"},
        "JPEG": {".jpg", ".jpeg"},
        "WEBP": {".webp"},
    }

    def to_python(self, data):
        if data and data.size > 2 * 1024 * 1024:
            raise forms.ValidationError("Размер аватара не должен превышать 2 МБ.")
        image = super().to_python(data)
        if image:
            extensions = self.allowed_extensions.get(image.image.format, set())
            if Path(image.name).suffix.lower() not in extensions:
                raise forms.ValidationError("Выберите PNG, JPEG или WebP с соответствующим расширением.")
        return image


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.CharField(label="Логин", widget=forms.TextInput(
        attrs={"autocomplete": "username", "autofocus": True},
    ))


class SignupForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(label="Электронная почта")
    first_name = forms.CharField(label="Имя", max_length=150)
    nickname = forms.CharField(label="Никнейм", max_length=40)
    avatar = AvatarField(label="Аватар", required=False)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email", "first_name", "nickname", "password1", "password2", "avatar")

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Profile.objects.create(
                user=user,
                nickname=self.cleaned_data["nickname"],
                avatar=self.cleaned_data["avatar"],
            )
        return user


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")
    nickname = forms.CharField(label="Никнейм", max_length=40)
    avatar = AvatarField(
        label="Аватар", required=False, help_text="PNG, JPEG или WebP, до 2 МБ.",
    )

    class Meta:
        model = Profile
        fields = ("email", "nickname", "avatar")

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.initial["email"] = user.email

    @transaction.atomic
    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit:
            self.user.email = self.cleaned_data["email"]
            self.user.save(update_fields=["email"])
        return profile
