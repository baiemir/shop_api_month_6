from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models

from .manage import CustomUserManager


class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, verbose_name="Email")

    # Обязателен только для суперпользователя (проверка в CustomUserManager и в clean())
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Номер телефона",
    )

    # Используется валидатором возраста при создании Product (см. common/validators.py)
    birthdate = models.DateField(
        blank=True,
        null=True,
        verbose_name="Дата рождения",
    )

    # Заполняются из Google (given_name/family_name) при входе через OAuth,
    # либо вручную при обычной регистрации.
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)

    class RegistrationSource(models.TextChoices):
        LOCAL = "local", "Local"
        GOOGLE = "google", "Google"
        FACEBOOK = "facebook", "Facebook"

    registration_source = models.CharField(
        max_length=20,
        choices=RegistrationSource.choices,
        default=RegistrationSource.LOCAL,
        verbose_name="Источник регистрации",
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    # last_login уже есть в AbstractBaseUser — отдельное поле не добавляем,
    # при входе через Google просто обновляем его вручную (см. GoogleLoginView).

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["phone_number"]  # phone_number обязателен только для суперпользователя

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.email

    def clean(self):
        super().clean()
        if self.is_superuser and not self.phone_number:
            raise ValidationError(
                {"phone_number": "Для суперпользователя номер телефона обязателен"}
            )
