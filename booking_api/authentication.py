import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection, transaction
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from booking_api.db import fetch_one


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Principal:
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    session_id: str

    @property
    def is_authenticated(self):
        return True


def _secret():
    if not settings.JWT_SECRET_KEY:
        raise ImproperlyConfigured("JWT_SECRET_KEY must be configured in the environment.")
    if len(settings.JWT_SECRET_KEY.encode("utf-8")) < 32:
        raise ImproperlyConfigured("JWT_SECRET_KEY must contain at least 32 bytes.")
    return settings.JWT_SECRET_KEY


def decode_token(token, expected_type):
    try:
        claims = jwt.decode(
            token,
            _secret(),
            algorithms=["HS256"],
            options={"require": ["sub", "sid", "jti", "type", "iat", "exp"]},
        )
    except (jwt.PyJWTError, ValueError) as exc:
        raise AuthenticationFailed("Недействительный или истёкший JWT.") from exc
    if claims.get("type") != expected_type:
        raise AuthenticationFailed("Недействительный тип JWT.")
    return claims


def _make_token(user_id, session_id, token_type, jti, expires_in):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "sid": str(session_id),
        "jti": str(jti),
        "type": token_type,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
    }
    return jwt.encode(claims, _secret(), algorithm="HS256")


def create_session(user, cursor=None):
    _secret()
    session_id = uuid.uuid4()
    refresh_jti = uuid.uuid4()
    refresh_expires = datetime.now(timezone.utc) + timedelta(
        seconds=settings.JWT_REFRESH_TOKEN_LIFETIME
    )
    if cursor is None:
        with connection.cursor() as session_cursor:
            session_cursor.execute(
                """
                INSERT INTO api_sessions (id, user_id, refresh_jti, expires_at)
                VALUES (%s, %s, %s, %s)
                """,
                (session_id, user["id"], refresh_jti, refresh_expires),
            )
    else:
        cursor.execute(
            """
            INSERT INTO api_sessions (id, user_id, refresh_jti, expires_at)
            VALUES (%s, %s, %s, %s)
            """,
            (session_id, user["id"], refresh_jti, refresh_expires),
        )
    return token_pair(user, session_id, refresh_jti)


def token_pair(user, session_id, refresh_jti):
    return {
        "access_token": _make_token(
            user["id"],
            session_id,
            "access",
            uuid.uuid4(),
            settings.JWT_ACCESS_TOKEN_LIFETIME,
        ),
        "refresh_token": _make_token(
            user["id"],
            session_id,
            "refresh",
            refresh_jti,
            settings.JWT_REFRESH_TOKEN_LIFETIME,
        ),
        "token_type": "Bearer",
        "expires_in": settings.JWT_ACCESS_TOKEN_LIFETIME,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
            "is_active": user["is_active"],
            "created_at": user["created_at"],
        },
    }


class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            raise AuthenticationFailed("Заголовок Authorization должен иметь формат Bearer <JWT>.")
        try:
            claims = decode_token(parts[1].decode("utf-8"), "access")
            user_id = int(claims["sub"])
            session_id = str(uuid.UUID(claims["sid"]))
        except (UnicodeDecodeError, KeyError, TypeError, ValueError) as exc:
            raise AuthenticationFailed("Недействительный JWT.") from exc

        row = fetch_one(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.is_active, s.id AS session_id
            FROM api_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.id = %s AND s.user_id = %s
              AND s.revoked_at IS NULL AND s.expires_at > CURRENT_TIMESTAMP
              AND u.is_active = TRUE
            """,
            (session_id, user_id),
        )
        if row is None:
            raise AuthenticationFailed("Сессия истекла, отозвана или пользователь деактивирован.")
        return (
            Principal(
                id=row["id"],
                email=row["email"],
                full_name=row["full_name"],
                role=row["role"],
                is_active=row["is_active"],
                session_id=str(row["session_id"]),
            ),
            claims,
        )

    def authenticate_header(self, request):
        return "Bearer"


def rotate_refresh_token(token):
    claims = decode_token(token, "refresh")
    try:
        user_id = int(claims["sub"])
        session_id = str(uuid.UUID(claims["sid"]))
        old_jti = str(uuid.UUID(claims["jti"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise AuthenticationFailed("Недействительный refresh token.") from exc

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT u.id, u.email, u.full_name, u.role, u.is_active, u.created_at
                FROM api_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.id = %s AND s.user_id = %s AND s.refresh_jti = %s
                  AND s.revoked_at IS NULL AND s.expires_at > CURRENT_TIMESTAMP
                  AND u.is_active = TRUE
                FOR UPDATE OF s
                """,
                (session_id, user_id, old_jti),
            )
            row = cursor.fetchone()
            if row is None:
                raise AuthenticationFailed("Refresh token недействителен или уже использован.")
            columns = [column[0] for column in cursor.description]
            user = dict(zip(columns, row))
            new_jti = uuid.uuid4()
            expires_at = datetime.now(timezone.utc) + timedelta(
                seconds=settings.JWT_REFRESH_TOKEN_LIFETIME
            )
            cursor.execute(
                """
                UPDATE api_sessions
                SET refresh_jti = %s, expires_at = %s
                WHERE id = %s
                """,
                (new_jti, expires_at, session_id),
            )
    return token_pair(user, session_id, new_jti)
