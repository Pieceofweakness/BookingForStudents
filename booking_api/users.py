from django.db import connection, transaction
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from booking_api.auth_views import register_user, user_representation
from booking_api.db import fetch_one, paginated, positive_id, validate_serializer
from booking_api.exceptions import UnprocessableEntity
from booking_api.serializers import UserPatchSerializer


def _is_admin(user):
    return user.role == "admin"


def _require_owner_or_admin(user, user_id):
    if user.id != user_id and not _is_admin(user):
        raise PermissionDenied("Можно изменять только собственный профиль.")


class UsersCollection(APIView):
    def initialize_request(self, request, *args, **kwargs):
        self._registration_request = request.method == "POST"
        return super().initialize_request(request, *args, **kwargs)

    def get_authenticators(self):
        if self._registration_request:
            return []
        return super().get_authenticators()

    def get_permissions(self):
        if self.request.method in ("POST", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated()]

    def post(self, request):
        return register_user(request)

    def get(self, request):
        if not _is_admin(request.user):
            raise PermissionDenied("Список пользователей доступен только администраторам.")

        conditions = []
        params = []
        role = request.query_params.get("role")
        if role:
            if role not in ("student", "teacher", "admin"):
                raise UnprocessableEntity({"role": ["Недопустимая роль."]})
            conditions.append("role = %s")
            params.append(role)
        is_active = request.query_params.get("is_active")
        if is_active is not None:
            if is_active.lower() not in ("true", "false"):
                raise UnprocessableEntity({"is_active": ["Ожидалось true или false."]})
            conditions.append("is_active = %s")
            params.append(is_active.lower() == "true")
        where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        page = paginated(
            request,
            f"""
            SELECT id, email, full_name, role, is_active, created_at
            FROM users{where} ORDER BY id
            """,
            f"SELECT COUNT(*) AS total FROM users{where}",
            tuple(params),
        )
        return Response(page)


@api_view(["GET", "PATCH"])
def user_detail(request, userId):
    user_id = positive_id(userId, "userId")
    row = fetch_one(
        """
        SELECT id, email, full_name, role, is_active, created_at
        FROM users WHERE id = %s
        """,
        (user_id,),
    )
    if row is None:
        raise NotFound("Пользователь не найден.")
    _require_owner_or_admin(request.user, user_id)

    if request.method == "GET":
        return Response(user_representation(row))

    data = validate_serializer(UserPatchSerializer(data=request.data))
    updates = {key: value.strip() for key, value in data.items()}
    if "email" in updates:
        updates["email"] = updates["email"].lower()
    columns = ", ".join(f"{column} = %s" for column in updates)
    values = list(updates.values())
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            UPDATE users SET {columns}, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            RETURNING id, email, full_name, role, is_active, created_at
            """,
            (*values, user_id),
        )
        updated = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
    return Response(user_representation(updated))


@api_view(["POST"])
def deactivate_user(request, userId):
    user_id = positive_id(userId, "userId")
    _require_owner_or_admin(request.user, user_id)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id, email, full_name, role, is_active, created_at
                """,
                (user_id,),
            )
            result = cursor.fetchone()
            if result is None:
                raise NotFound("Пользователь не найден.")
            row = dict(zip([column[0] for column in cursor.description], result))
            cursor.execute(
                """
                UPDATE api_sessions SET revoked_at = CURRENT_TIMESTAMP
                WHERE user_id = %s AND revoked_at IS NULL
                """,
                (user_id,),
            )
    return Response(user_representation(row))


@api_view(["GET"])
def user_bookings(request, userId):
    user_id = positive_id(userId, "userId")
    if request.user.id != user_id and not _is_admin(request.user):
        raise PermissionDenied("Записи доступны только их владельцу или администратору.")
    if fetch_one("SELECT id FROM users WHERE id = %s", (user_id,)) is None:
        raise NotFound("Пользователь не найден.")
    conditions = ["student_id = %s"]
    params = [user_id]
    booking_status = request.query_params.get("status")
    if booking_status:
        if booking_status not in ("active", "cancelled", "attended"):
            raise UnprocessableEntity({"status": ["Недопустимый статус записи."]})
        conditions.append("status = %s")
        params.append(booking_status)
    where = " WHERE " + " AND ".join(conditions)
    return Response(
        paginated(
            request,
            f"""
            SELECT id, slot_id, student_id, status, created_at, cancelled_at, cancel_reason
            FROM bookings{where} ORDER BY created_at DESC, id DESC
            """,
            f"SELECT COUNT(*) AS total FROM bookings{where}",
            tuple(params),
        )
    )


@api_view(["GET"])
def user_notifications(request, userId):
    user_id = positive_id(userId, "userId")
    if request.user.id != user_id and not _is_admin(request.user):
        raise PermissionDenied("Уведомления доступны только их владельцу или администратору.")
    if fetch_one("SELECT id FROM users WHERE id = %s", (user_id,)) is None:
        raise NotFound("Пользователь не найден.")
    conditions = ["user_id = %s"]
    params = [user_id]
    notification_status = request.query_params.get("status")
    if notification_status:
        if notification_status not in ("pending", "sent", "failed"):
            raise UnprocessableEntity({"status": ["Недопустимый статус уведомления."]})
        conditions.append("status = %s")
        params.append(notification_status)
    where = " WHERE " + " AND ".join(conditions)
    return Response(
        paginated(
            request,
            f"""
            SELECT id, user_id, booking_id, type, sent_at, status, error_message
            FROM notifications{where} ORDER BY sent_at DESC NULLS LAST, id DESC
            """,
            f"SELECT COUNT(*) AS total FROM notifications{where}",
            tuple(params),
        )
    )
