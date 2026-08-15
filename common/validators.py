from datetime import date

from rest_framework import serializers

MIN_AGE_TO_CREATE_PRODUCT = 18


def _calculate_age(birthdate: date, today: date | None = None) -> int:
    today = today or date.today()
    return today.year - birthdate.year - (
        (today.month, today.day) < (birthdate.month, birthdate.day)
    )


def validate_age_from_token(request):
    """
    Проверяет возраст пользователя по birthdate, зашитой в JWT-токен
    (см. users/token_serializers.py: CustomTokenObtainPairSerializer).

    Читает claim прямо из request.auth (объект AccessToken ведёт себя
    как словарь), в БД не ходит.
    """

    token = getattr(request, "auth", None)

    if token is None:
        raise serializers.ValidationError(
            "Укажите дату рождения, чтобы создать продукт."
        )

    birthdate_str = token.get("birthdate")

    if not birthdate_str:
        raise serializers.ValidationError(
            "Укажите дату рождения, чтобы создать продукт."
        )

    birthdate = date.fromisoformat(birthdate_str)
    age = _calculate_age(birthdate)

    if age < MIN_AGE_TO_CREATE_PRODUCT:
        raise serializers.ValidationError(
            "Вам должно быть 18 лет, чтобы создать продукт."
        )

    return birthdate
