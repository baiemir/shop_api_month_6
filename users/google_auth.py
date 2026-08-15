from django.conf import settings
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token


def verify_google_id_token(token: str) -> dict:
    """
    Проверяет ID-токен, полученный фронтендом от Google Sign-In,
    и возвращает payload (email, given_name, family_name, ...).

    settings.GOOGLE_OAUTH_CLIENT_ID берётся из Client ID,
    созданного в Google Cloud Console (OAuth 2.0 Client ID).
    """
    idinfo = id_token.verify_oauth2_token(
        token,
        google_requests.Request(),
        settings.GOOGLE_OAUTH_CLIENT_ID,
    )

    if idinfo.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise ValueError("Неверный издатель токена")

    return idinfo
