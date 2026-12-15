import hashlib
import json
import re
from collections.abc import Callable

from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from rest_framework.response import Response

from booking_api.exceptions import Conflict, UnprocessableEntity


def fetch_one(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [column[0] for column in cursor.description]
        return dict(zip(columns, row))


def fetch_all(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def execute(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def positive_id(value, field="id"):
    if not re.fullmatch(r"[1-9][0-9]*", str(value)):
        raise UnprocessableEntity({field: ["Ожидалось положительное целое число."]})
    return int(value)


def page_parameters(request):
    try:
        page = int(request.query_params.get("page", "1"))
        limit = int(request.query_params.get("limit", "20"))
    except (TypeError, ValueError):
        raise UnprocessableEntity({"page": ["page и limit должны быть целыми числами."]})
    if page < 1:
        raise UnprocessableEntity({"page": ["page должен быть не меньше 1."]})
    if limit < 1 or limit > 100:
        raise UnprocessableEntity({"limit": ["limit должен быть от 1 до 100."]})
    return page, limit


def paginated(request, select_sql, count_sql, params=()):
    page, limit = page_parameters(request)
    total_row = fetch_one(count_sql, params)
    items = fetch_all(
        f"{select_sql} LIMIT %s OFFSET %s",
        (*params, limit, (page - 1) * limit),
    )
    return {"items": items, "page": page, "limit": limit, "total": total_row["total"]}


def idempotent_response(request, operation, callback: Callable[[], Response]):
    key = request.headers.get("Idempotency-Key")
    if key is None:
        return callback()
    if not 8 <= len(key) <= 128:
        raise UnprocessableEntity(
            {"Idempotency-Key": ["Ключ должен содержать от 8 до 128 символов."]}
        )

    actor = getattr(request.user, "id", None)
    actor_scope = str(actor) if actor is not None else "anonymous"
    try:
        payload = json.dumps(
            request.data,
            sort_keys=True,
            separators=(",", ":"),
            cls=DjangoJSONEncoder,
        )
    except (TypeError, ValueError):
        raise UnprocessableEntity({"request": ["Тело запроса не может быть обработано."]})
    request_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO api_idempotency (
                    operation, actor_scope, idempotency_key, request_hash
                )
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (operation, actor_scope, idempotency_key) DO NOTHING
                """,
                (operation, actor_scope, key, request_hash),
            )
            created = cursor.rowcount == 1
            cursor.execute(
                """
                SELECT request_hash, response_status, response_body
                FROM api_idempotency
                WHERE operation = %s AND actor_scope = %s AND idempotency_key = %s
                FOR UPDATE
                """,
                (operation, actor_scope, key),
            )
            stored_hash, stored_status, stored_body = cursor.fetchone()
            if stored_hash != request_hash:
                raise Conflict("Этот Idempotency-Key уже использован для другого запроса.")
            if not created:
                if stored_status is None:
                    raise Conflict("Предыдущий запрос с этим ключом ещё не завершён.")
                if isinstance(stored_body, str):
                    stored_body = json.loads(stored_body)
                return Response(stored_body, status=stored_status)

        response = callback()
        body = json.dumps(response.data, cls=DjangoJSONEncoder) if response.data is not None else None
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE api_idempotency
                SET response_status = %s, response_body = %s::jsonb
                WHERE operation = %s AND actor_scope = %s AND idempotency_key = %s
                """,
                (response.status_code, body, operation, actor_scope, key),
            )
        return response


def validate_serializer(serializer):
    if not serializer.is_valid():
        raise UnprocessableEntity(serializer.errors)
    return serializer.validated_data
