from django.db import connection, transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.fields import DateTimeField
from rest_framework.response import Response

from booking_api.db import fetch_one, idempotent_response, paginated, positive_id, validate_serializer
from booking_api.exceptions import Conflict, UnprocessableEntity
from booking_api.serializers import SlotCreateSerializer, SlotPatchSerializer, SlotReplaceSerializer
from booking_api.webhooks import send_webhook

SLOT_COLUMNS = """
    id, teacher_id, title, description, starts_at, ends_at, location, format,
    online_url, capacity, is_recurring, recurrence_rule, status, created_at, updated_at
"""


def _slot_details(row):
    count = fetch_one(
        "SELECT COUNT(*) AS occupied FROM bookings WHERE slot_id = %s AND status = 'active'",
        (row["id"],),
    )["occupied"]
    return {
        **row,
        "occupied": count,
        "available": max(0, row["capacity"] - count),
    }


def get_slot(slot_id, lock=False):
    query = f"SELECT {SLOT_COLUMNS} FROM slots WHERE id = %s"
    if lock:
        query += " FOR UPDATE"
    row = fetch_one(query, (slot_id,))
    if row is None:
        raise NotFound("Мероприятие не найдено.")
    return row


def require_slot_owner_or_admin(user, slot):
    if user.role != "admin" and slot["teacher_id"] != user.id:
        raise PermissionDenied("Операция доступна только преподавателю-владельцу или администратору.")


def _require_slot_visibility(user, slot):
    if slot["status"] != "published" and user.role != "admin" and slot["teacher_id"] != user.id:
        raise PermissionDenied("Черновики и закрытые мероприятия доступны только владельцу и администратору.")


def _slot_input(row):
    return {
        key: row[key]
        for key in (
            "title",
            "description",
            "starts_at",
            "ends_at",
            "location",
            "format",
            "online_url",
            "capacity",
            "is_recurring",
            "recurrence_rule",
        )
    }


def _check_role(user):
    if user.role not in ("teacher", "admin"):
        raise PermissionDenied("Создавать мероприятия могут только преподаватели и администраторы.")


@api_view(["GET", "POST"])
def slots_collection(request):
    if request.method == "POST":
        _check_role(request.user)
        data = validate_serializer(SlotCreateSerializer(data=request.data))

        def create_slot():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO slots (
                        teacher_id, title, description, starts_at, ends_at, location,
                        format, online_url, capacity, is_recurring, recurrence_rule
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        request.user.id,
                        data["title"],
                        data.get("description"),
                        data["starts_at"],
                        data["ends_at"],
                        data.get("location"),
                        data["format"],
                        data.get("online_url"),
                        data["capacity"],
                        data.get("is_recurring", False),
                        data.get("recurrence_rule"),
                    ),
                )
                slot_id = cursor.fetchone()[0]
            row = _slot_details(get_slot(slot_id))
            return Response(row, status=status.HTTP_201_CREATED)

        return idempotent_response(request, "createSlot", create_slot)

    conditions = []
    params = []
    if request.user.role == "student":
        conditions.append("status = 'published'")
    elif request.user.role == "teacher":
        conditions.append("(status = 'published' OR teacher_id = %s)")
        params.append(request.user.id)

    slot_status = request.query_params.get("status")
    if slot_status:
        if slot_status not in ("draft", "published", "cancelled", "completed"):
            raise UnprocessableEntity({"status": ["Недопустимый статус мероприятия."]})
        if request.user.role == "student" and slot_status != "published":
            raise PermissionDenied("Студентам доступны только опубликованные мероприятия.")
        conditions.append("status = %s")
        params.append(slot_status)

    slot_format = request.query_params.get("format")
    if slot_format:
        if slot_format not in ("offline", "online", "hybrid"):
            raise UnprocessableEntity({"format": ["Недопустимый формат мероприятия."]})
        conditions.append("format = %s")
        params.append(slot_format)

    teacher_id = request.query_params.get("teacher_id")
    if teacher_id:
        conditions.append("teacher_id = %s")
        params.append(positive_id(teacher_id, "teacher_id"))

    for query_name, operator in (("from", ">="), ("to", "<=")):
        value = request.query_params.get(query_name)
        if value:
            try:
                parsed = DateTimeField().run_validation(value)
            except ValidationError as exc:
                raise UnprocessableEntity({query_name: ["Ожидалась дата-время ISO 8601."]}) from exc
            conditions.append(f"starts_at {operator} %s")
            params.append(parsed)

    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    result = paginated(
        request,
        f"""
        SELECT {SLOT_COLUMNS},
               (SELECT COUNT(*) FROM bookings b
                WHERE b.slot_id = slots.id AND b.status = 'active')::integer AS occupied,
               GREATEST(capacity - (SELECT COUNT(*) FROM bookings b
                WHERE b.slot_id = slots.id AND b.status = 'active'), 0)::integer AS available
        FROM slots{where} ORDER BY starts_at, id
        """,
        f"SELECT COUNT(*) AS total FROM slots{where}",
        tuple(params),
    )
    return Response(result)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
def slot_detail(request, slotId):
    slot_id = positive_id(slotId, "slotId")
    slot = get_slot(slot_id)
    _require_slot_visibility(request.user, slot)

    if request.method == "GET":
        return Response(_slot_details(slot))

    require_slot_owner_or_admin(request.user, slot)
    if slot["status"] != "draft":
        raise Conflict("Изменять или удалять можно только мероприятие в статусе draft.")

    if request.method == "DELETE":
        with transaction.atomic():
            locked = get_slot(slot_id, lock=True)
            require_slot_owner_or_admin(request.user, locked)
            if fetch_one("SELECT id FROM bookings WHERE slot_id = %s LIMIT 1", (slot_id,)):
                raise Conflict("Нельзя удалить слот, у которого есть записи.")
            if fetch_one("SELECT id FROM waitlist WHERE slot_id = %s LIMIT 1", (slot_id,)):
                raise Conflict("Нельзя удалить слот, у которого есть очередь ожидания.")
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM slots WHERE id = %s", (slot_id,))
        return Response(status=status.HTTP_204_NO_CONTENT)

    with transaction.atomic():
        locked = get_slot(slot_id, lock=True)
        require_slot_owner_or_admin(request.user, locked)
        if locked["status"] != "draft":
            raise Conflict("Изменять можно только мероприятие в статусе draft.")
        if request.method == "PUT":
            values = validate_serializer(SlotReplaceSerializer(data=request.data))
        else:
            current = _slot_input(locked)
            changes = validate_serializer(SlotPatchSerializer(data=request.data, context={"current": current}))
            values = {**current, **changes}

        active_count = fetch_one(
            "SELECT COUNT(*) AS total FROM bookings WHERE slot_id = %s AND status = 'active'",
            (slot_id,),
        )["total"]
        if values["capacity"] < active_count:
            raise Conflict("Вместимость не может быть меньше количества активных записей.")

        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE slots
                SET title = %s, description = %s, starts_at = %s, ends_at = %s,
                    location = %s, format = %s, online_url = %s, capacity = %s,
                    is_recurring = %s, recurrence_rule = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (
                    values["title"],
                    values.get("description"),
                    values["starts_at"],
                    values["ends_at"],
                    values.get("location"),
                    values["format"],
                    values.get("online_url"),
                    values["capacity"],
                    values.get("is_recurring", False),
                    values.get("recurrence_rule"),
                    slot_id,
                ),
            )
        return Response(_slot_details(get_slot(slot_id)))


def _transition_slot(request, slotId, from_status, to_status):
    slot_id = positive_id(slotId, "slotId")
    with transaction.atomic():
        slot = get_slot(slot_id, lock=True)
        require_slot_owner_or_admin(request.user, slot)
        if slot["status"] != from_status:
            raise Conflict(f"Переход {slot['status']} → {to_status} недопустим.")
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE slots SET status = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (to_status, slot_id),
            )
            if to_status == "cancelled":
                cursor.execute(
                    """
                    INSERT INTO notifications (user_id, booking_id, type, status)
                    SELECT student_id, id, 'booking_cancelled', 'pending'
                    FROM bookings
                    WHERE slot_id = %s AND status = 'active'
                    """,
                    (slot_id,),
                )
                cursor.execute(
                    """
                    UPDATE waitlist SET status = 'expired'
                    WHERE slot_id = %s AND status IN ('waiting', 'notified')
                    """,
                    (slot_id,),
                )
    send_webhook(f"slot_{to_status}", slot_id, to_status)
    return Response(_slot_details(get_slot(slot_id)))


@api_view(["POST"])
def publish_slot(request, slotId):
    return _transition_slot(request, slotId, "draft", "published")


@api_view(["POST"])
def cancel_slot(request, slotId):
    return _transition_slot(request, slotId, "published", "cancelled")


@api_view(["POST"])
def complete_slot(request, slotId):
    return _transition_slot(request, slotId, "published", "completed")


@api_view(["GET"])
def slot_bookings(request, slotId):
    slot_id = positive_id(slotId, "slotId")
    slot = get_slot(slot_id)
    require_slot_owner_or_admin(request.user, slot)
    conditions = ["slot_id = %s"]
    params = [slot_id]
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
            FROM bookings{where} ORDER BY created_at, id
            """,
            f"SELECT COUNT(*) AS total FROM bookings{where}",
            tuple(params),
        )
    )


@api_view(["GET"])
def slot_waitlist(request, slotId):
    slot_id = positive_id(slotId, "slotId")
    slot = get_slot(slot_id)
    require_slot_owner_or_admin(request.user, slot)
    return Response(
        paginated(
            request,
            """
            SELECT id, slot_id, student_id, position, status, created_at, notified_at
            FROM waitlist WHERE slot_id = %s ORDER BY position, id
            """,
            "SELECT COUNT(*) AS total FROM waitlist WHERE slot_id = %s",
            (slot_id,),
        )
    )
