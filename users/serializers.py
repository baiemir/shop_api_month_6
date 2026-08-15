from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """
    Сериализатор регистрации. Строится на ModelSerializer, поэтому
    Swagger (drf-yasg / drf-spectacular) сам вытащит поля и типы —
    никаких доп. настроек для схемы не нужно.
    """

    password = serializers.CharField(
        write_only=True, min_length=8, style={"input_type": "password"}
    )
    password2 = serializers.CharField(
        write_only=True, min_length=8, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = ("email", "password", "password2", "phone_number", "first_name", "last_name")

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password": "Пароли не совпадают"})
        return attrs

    def validate_phone_number(self, value):
        # Для обычного пользователя поле необязательно (может быть пустым),
        # но если указано — проверяем базовый формат.
        if value and not value.replace("+", "").isdigit():
            raise serializers.ValidationError("Некорректный формат номера телефона")
        return value

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    """
    Сериализатор логина по email + паролю.
    Обычный Serializer тоже прекрасно отображается в Swagger.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        # authenticate() сам подставит email в kwargs под USERNAME_FIELD,
        # т.к. в модели USERNAME_FIELD = "email"
        user = authenticate(email=email, password=password)

        if not user:
            raise serializers.ValidationError("Неверный email или пароль")
        if not user.is_active:
            raise serializers.ValidationError("Пользователь деактивирован")

        attrs["user"] = user
        return attrs
