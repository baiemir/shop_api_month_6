from django.contrib.auth.base_user import BaseUserManager


class CustomUserManager(BaseUserManager):
    """
    Менеджер для кастомной модели пользователя, где email
    является полем для входа (USERNAME_FIELD) вместо username.
    """

    def create_user(self, email, password=None, phone_number=None, **extra_fields):
        if not email:
            raise ValueError("Поле email обязательно для регистрации")

        email = self.normalize_email(email)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        # Если phone_number передали через kwargs (например, при createsuperuser)
        if not phone_number and "phone_number" in extra_fields:
            phone_number = extra_fields.pop("phone_number")

        # Обязательная проверка телефона для суперпользователя
        if extra_fields.get("is_superuser") and not phone_number:
            raise ValueError("Для суперпользователя номер телефона обязателен")

        user = self.model(email=email, phone_number=phone_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, phone_number=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True")

        # Если телефон пришел в extra_fields от createsuperuser
        if not phone_number and "phone_number" in extra_fields:
            phone_number = extra_fields.pop("phone_number")

        if not phone_number:
            raise ValueError("Для суперпользователя номер телефона обязателен")

        return self.create_user(
            email=email, password=password, phone_number=phone_number, **extra_fields
        )