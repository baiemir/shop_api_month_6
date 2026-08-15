# Итоговая структура (все 3 домашки объединены)

```
project/
├── users/
│   ├── managers.py            — CustomUserManager (домашка 1)
│   ├── models.py               — CustomUser: email, phone_number, birthdate, registration_source (домашки 1, 3, 4)
│   ├── serializers.py          — RegisterSerializer, LoginSerializer (домашка 1)
│   ├── token_serializers.py    — CustomTokenObtainPairSerializer/View, birthdate в JWT (домашка 3)
│   ├── permissions.py          — IsModerator (домашка 2)
│   ├── google_auth.py          — верификация Google ID-токена (домашка 4)
│   └── views.py                — RegisterView, LoginView, GoogleLoginView
├── products/
│   ├── serializers.py          — ProductSerializer + проверка возраста (домашка 3)
│   └── views.py                — ProductViewSet с IsModerator | IsOwner (домашка 2)
├── common/
│   └── validators.py           — validate_age_from_token (домашка 3)
└── urls.py                     — сборка всех эндпоинтов
```

## 1. settings.py
```python
AUTH_USER_MODEL = "users.CustomUser"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
}
```
Прописывается **до первой миграции**.

## 2. Миграции
```bash
python manage.py makemigrations users products
python manage.py migrate
```

## 3. Суперпользователь (обязателен phone_number)
```python
User.objects.create_superuser(
    email="admin@example.com",
    password="strongpassword123",
    phone_number="+998901234567",
)
```

## 4. Как всё связано между собой

1. **Регистрация** (`RegisterView` → `RegisterSerializer`) — создаёт `CustomUser`
   через `CustomUserManager`. `phone_number` необязателен для обычного юзера,
   `birthdate` тоже необязателен на этом шаге.

2. **Логин** (`LoginView` / `CustomTokenObtainPairView`) — выдаёт JWT, в payload
   которого зашит `birthdate` (ISO-строка или `null`).

3. **Создание Product** (`ProductViewSet.create` → `ProductSerializer.validate`) —
   дергает `validate_age_from_token(request)` из `common/validators.py`,
   который читает `birthdate` прямо из `request.auth` (токена), без похода в БД:
   - нет claim'а → `"Укажите дату рождения, чтобы создать продукт."`
   - возраст < 18 → `"Вам должно быть 18 лет, чтобы создать продукт."`

4. **Просмотр/изменение/удаление чужих Product** — решает `IsModerator`
   (`users/permissions.py`): пускает только `is_staff=True`, но **не** на `POST`.
   В `ProductViewSet.get_permissions()` он комбинируется с `IsOwner` через `|`,
   так что доступ получает либо модератор, либо владелец объекта.

## 5. Swagger
`RegisterSerializer` и `LoginSerializer` — обычные DRF-сериализаторы без
кастомного `to_representation`, поэтому drf-yasg/drf-spectacular строят по ним
схему автоматически, никаких доп. настроек не требуется.

## 6. Вход через Google (OAuth 2.0)

### 6.1 Настройка в Google Cloud Console
1. Заходим на https://console.cloud.google.com/ → создаём (или выбираем) проект.
2. **APIs & Services → OAuth consent screen** — заполняем название приложения,
   email поддержки, добавляем себя в тестовые пользователи (пока приложение
   не опубликовано).
3. **APIs & Services → Credentials → Create Credentials → OAuth client ID**.
   - Тип приложения: `Web application`.
   - Authorized JavaScript origins: адрес фронтенда (например `http://localhost:3000`).
   - Authorized redirect URIs: если используется redirect-flow, а не только
     Google Sign-In кнопка на фронте — указать нужный callback URL.
4. Получаем **Client ID** и **Client Secret**. Для нашей схемы (фронт сам
   получает `id_token` через Google Sign-In и присылает его нам) реально
   нужен только **Client ID** — он используется для верификации токена
   на бэкенде.

### 6.2 settings.py
```python
GOOGLE_OAUTH_CLIENT_ID = env("GOOGLE_OAUTH_CLIENT_ID")  # значение из Credentials
```

### 6.3 Зависимости
```bash
pip install google-auth
```

### 6.4 Как это работает
1. Фронтенд авторизует пользователя через Google Sign-In и получает `id_token`.
2. Фронтенд шлёт его на `POST /api/auth/google/`.
3. `GoogleLoginView` проверяет токен через `google_auth.verify_google_id_token`
   (сверяет подпись и `iss` — что токен реально от Google).
4. Из payload берутся `email`, `given_name`, `family_name`.
5. Пользователь ищется/создаётся по `email`:
   - если создаётся впервые — `registration_source="google"`,
     пароль делается `unusable` (логин по паролю для такого юзера невозможен).
   - если уже существует — `first_name`/`last_name` обновляются свежими
     данными из Google.
   - в обоих случаях: `is_active=True`, `last_login` обновляется вручную
     (`timezone.now()`), т.к. это не стандартный `django.contrib.auth.login()`.
6. Пользователю выдаётся обычный JWT (через `CustomTokenObtainPairSerializer`),
   так что дальше `birthdate`-валидатор для `Product` и `IsModerator`
   работают одинаково — неважно, зашёл человек через email/пароль или Google.