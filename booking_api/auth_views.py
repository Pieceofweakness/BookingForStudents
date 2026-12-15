from django.contrib.auth.hashers import check_password, make_password
from django.db import connection, transaction
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import AuthenticationFailed, NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from booking_api.authentication import create_session, rotate_refresh_token
from booking_api.db import execute, fetch_one, idempotent_response, validate_serializer
from booking_api.serializers import LoginSerializer, RefreshSerializer, RegisterSerializer


DUMMY_PASSWORD_HASH = make_password("not-a-real-booking-account-password")


def user_representation(row):
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "is_active": row["is_active"],
        "created_at": row["created_at"],
    }


def register_user(request):
    data = validate_serializer(RegisterSerializer(data=request.data))
    email = data["email"].strip().lower()
    full_name = data["full_name"].strip()
    if len(full_name) < 2:
        from booking_api.exceptions import UnprocessableEntity

        raise UnprocessableEntity({"full_name": ["Имя должно содержать не менее 2 символов."]})

    def create_user():
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (email, password_hash, full_name, role)
                    VALUES (%s, %s, %s, 'student')
                    RETURNING id, email, full_name, role, is_active, created_at
                    """,
                    (email, make_password(data["password"]), full_name),
                )
                row = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
        return Response(user_representation(row), status=status.HTTP_201_CREATED)

    return idempotent_response(request, "createUser", create_user)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    data = validate_serializer(LoginSerializer(data=request.data))
    email = data["email"].strip().lower()
    user = fetch_one(
        """
        SELECT id, email, password_hash, full_name, role, is_active, created_at
        FROM users WHERE email = %s
        """,
        (email,),
    )
    encoded_password = user["password_hash"] if user else DUMMY_PASSWORD_HASH
    try:
        valid_password = check_password(data["password"], encoded_password)
    except ValueError:
        valid_password = False
    if user is None or not valid_password or not user["is_active"]:
        raise AuthenticationFailed("Email или пароль неверны.")
    return Response(create_session(user), status=status.HTTP_200_OK)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def refresh(request):
    data = validate_serializer(RefreshSerializer(data=request.data))
    return Response(rotate_refresh_token(data["refresh_token"]), status=status.HTTP_200_OK)


@api_view(["POST"])
def logout(request):
    execute(
        """
        UPDATE api_sessions SET revoked_at = CURRENT_TIMESTAMP
        WHERE id = %s AND revoked_at IS NULL
        """,
        (request.user.session_id,),
    )
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
def current_user(request):
    row = fetch_one(
        """
        SELECT id, email, full_name, role, is_active, created_at
        FROM users WHERE id = %s
        """,
        (request.user.id,),
    )
    if row is None:
        raise NotFound("Пользователь не найден.")
    return Response(user_representation(row))
