from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .google_auth import verify_google_id_token
from .models import CustomUser
from .serializers import RegisterSerializer, LoginSerializer
from .token_serializers import CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer


class LoginView(APIView):
    """
    Логин по email/паролю. Токен выпускаем через кастомный сериализатор,
    чтобы birthdate сразу попал в payload (используется валидатором
    возраста при создании Product).
    """

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        refresh = CustomTokenObtainPairSerializer.get_token(user)
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_200_OK,
        )


class GoogleLoginView(APIView):
    """
    Вход через Google.

    Фронтенд получает id_token через Google Sign-In (OAuth 2.0 Client ID
    из Google Cloud Console) и присылает его сюда:

        POST /api/auth/google/
        {"id_token": "<google id_token>"}

    Правила:
    - given_name/family_name из Google сохраняются в first_name/last_name.
    - Пользователь всегда становится is_active=True.
    - last_login обновляется вручную (не через стандартный login()).
    - registration_source = "google" для новых пользователей.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        google_token = request.data.get("id_token")
        if not google_token:
            return Response(
                {"detail": "Поле id_token обязательно"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = verify_google_id_token(google_token)
        except ValueError:
            return Response(
                {"detail": "Невалидный Google id_token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        email = payload.get("email")
        if not email:
            return Response(
                {"detail": "Google не вернул email"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        given_name = payload.get("given_name", "")
        family_name = payload.get("family_name", "")

        user, created = CustomUser.objects.get_or_create(
            email=email,
            defaults={
                "first_name": given_name,
                "last_name": family_name,
                "registration_source": CustomUser.RegistrationSource.GOOGLE,
                "is_active": True,
            },
        )

        if created:
            # Пароль по обычной схеме не задавался — логиниться паролем нельзя
            user.set_unusable_password()
        else:
            # На случай, если имя/фамилия в Google изменились с прошлого входа
            user.first_name = given_name or user.first_name
            user.last_name = family_name or user.last_name
            user.is_active = True

        user.last_login = timezone.now()
        user.save()

        token = CustomTokenObtainPairSerializer.get_token(user)
        return Response(
            {
                "access": str(token.access_token),
                "refresh": str(token),
                "created": created,
            },
            status=status.HTTP_200_OK,
        )
