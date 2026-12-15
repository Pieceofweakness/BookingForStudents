from django.db import connection, transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from booking_api.db import fetch_one, idempotent_response, paginated, positive_id, validate_serializer
from booking_api.exceptions import Conflict, UnprocessableEntity
from booking_api.serializers import BookingCancelSerializer, BookingCreateSerializer
from booking_api.slots import require_slot_owner_or_admin


BOOKING_COLUMNS = """
    b.id, b.slot_id, b.student_id, b.status, b.created_at, b.cancelled_at, b.cancel_reason
"""


def _booking_with_access(booking_id):
    row = fetch_one(
        f"""
        SELECT {BOOKING_COLUMNS}, s.teacher_id
        FROM bookings b JOIN slots s ON s.id = b.slot_id
        WHERE b.id = %s
        """,
        (booking_id,),
    )
    if row is None:
        raise NotFound("Запись не найдена.")
    return row


def _require_booking_access(user, booking):
    if (
        user.role != "admin"
        and user.id != booking["student_id"]
        and user.id != booking["teacher_id"]
    ):
        raise PermissionDenied("Запись доступна только её владельцу, преподавателю слота или администратору.")


@api_view(["GET", "POST"])
def bookings_collection(request):
    if request.method == "POST":
        if request.user.role != "student":
            raise PermissionDenied("Записываться на мероприятия могут только студенты.")
        data = validate_serializer(BookingCreateSerializer(data=request.data))
        slot_id = data["slot_id"]

        def create_booking():
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT id, status, capacity FROM slots WHERE id = %s FOR UPDATE",
                        (slot_id,),
                    )
                    slot = cursor.fetchone()
                    if slot is None:
                        raise NotFound("Мероприятие не найдено.")
                    if slot[1] != "published":
                        raise Conflict("Записаться можно только на опубликованное мероприятие.")
                    cursor.execute(
                        """
                        SELECT COUNT(*) FROM bookings
                        WHERE slot_id = %s AND status = 'active'
                        """,
                        (slot_id,),
                    )
                    occupied = cursor.fetchone()[0]
                    if occupied >= slot[2]:
                        raise UnprocessableEntity(
                            {
                                "slot_id": [
                                    "Свободных мест нет; воспользуйтесь листом ожидания."
                                ]
                            }
                        )
                    cursor.execute(
                        """
                        INSERT INTO bookings (slot_id, student_id, status)
                        VALUES (%s, %s, 'active')
                        RETURNING id, slot_id, student_id, status, created_at, cancelled_at, cancel_reason
                        """,
                        (slot_id, request.user.id),
                    )
                    row = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
                    cursor.execute(
                        """
                        INSERT INTO notifications (user_id, booking_id, type, status)
                        VALUES (%s, %s, 'booking_confirmed', 'pending')
                        """,
                        (request.user.id, row["id"]),
                    )
            return Response(row, status=status.HTTP_201_CREATED)

        return idempotent_response(request, "createBooking", create_booking)

    conditions = []
    params = []
    if request.user.role == "student":
        conditions.append("b.student_id = %s")
        params.append(request.user.id)
    elif request.user.role == "teacher":
        conditions.append("s.teacher_id = %s")
        params.append(request.user.id)

    for query_name, column in (("slot_id", "b.slot_id"), ("student_id", "b.student_id")):
        value = request.query_params.get(query_name)
        if value:
            conditions.append(f"{column} = %s")
            params.append(positive_id(value, query_name))
    booking_status = request.query_params.get("status")
    if booking_status:
        if booking_status not in ("active", "cancelled", "attended"):
            raise UnprocessableEntity({"status": ["Недопустимый статус записи."]})
        conditions.append("b.status = %s")
        params.append(booking_status)

    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    result = paginated(
        request,
        f"""
        SELECT {BOOKING_COLUMNS} FROM bookings b
        JOIN slots s ON s.id = b.slot_id{where}
        ORDER BY b.created_at DESC, b.id DESC
        """,
        f"SELECT COUNT(*) AS total FROM bookings b JOIN slots s ON s.id = b.slot_id{where}",
        tuple(params),
    )
    return Response(result)


@api_view(["GET"])
def booking_detail(request, bookingId):
    booking_id = positive_id(bookingId, "bookingId")
    booking = _booking_with_access(booking_id)
    _require_booking_access(request.user, booking)
    return Response({key: value for key, value in booking.items() if key != "teacher_id"})


@api_view(["POST"])
def cancel_booking(request, bookingId):
    booking_id = positive_id(bookingId, "bookingId")
    data = validate_serializer(BookingCancelSerializer(data=request.data or {}))
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {BOOKING_COLUMNS}, s.teacher_id
                FROM bookings b JOIN slots s ON s.id = b.slot_id
                WHERE b.id = %s FOR UPDATE OF b
                """,
                (booking_id,),
            )
            result = cursor.fetchone()
            if result is None:
                raise NotFound("Запись не найдена.")
            booking = dict(zip([column[0] for column in cursor.description], result))
            _require_booking_access(request.user, booking)
            if booking["status"] != "active":
                raise Conflict("Отменить можно только активную запись.")
            cursor.execute(
                """
                UPDATE bookings
                SET status = 'cancelled', cancelled_at = CURRENT_TIMESTAMP,
                    cancel_reason = %s
                WHERE id = %s
                RETURNING id, slot_id, student_id, status, created_at, cancelled_at, cancel_reason
                """,
                (data.get("cancel_reason"), booking_id),
            )
            updated = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
            cursor.execute(
                """
                INSERT INTO notifications (user_id, booking_id, type, status)
                VALUES (%s, %s, 'booking_cancelled', 'pending')
                """,
                (booking["student_id"], booking_id),
            )
            cursor.execute(
                """
                SELECT id, student_id FROM waitlist
                WHERE slot_id = %s AND status = 'waiting'
                ORDER BY position, id
                FOR UPDATE SKIP LOCKED LIMIT 1
                """,
                (booking["slot_id"],),
            )
            promoted = cursor.fetchone()
            if promoted is not None:
                waitlist_id, student_id = promoted
                cursor.execute(
                    """
                    UPDATE waitlist SET status = 'notified', notified_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    (waitlist_id,),
                )
                cursor.execute(
                    """
                    INSERT INTO notifications (user_id, type, status)
                    VALUES (%s, 'waitlist_promoted', 'pending')
                    """,
                    (student_id,),
                )
    return Response(updated)


@api_view(["POST"])
def attend_booking(request, bookingId):
    booking_id = positive_id(bookingId, "bookingId")
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {BOOKING_COLUMNS}, s.teacher_id
                FROM bookings b JOIN slots s ON s.id = b.slot_id
                WHERE b.id = %s FOR UPDATE OF b
                """,
                (booking_id,),
            )
            result = cursor.fetchone()
            if result is None:
                raise NotFound("Запись не найдена.")
            booking = dict(zip([column[0] for column in cursor.description], result))
            require_slot_owner_or_admin(request.user, {"teacher_id": booking["teacher_id"]})
            if booking["status"] != "active":
                raise Conflict("Посещение можно отметить только для активной записи.")
            cursor.execute(
                """
                UPDATE bookings SET status = 'attended'
                WHERE id = %s
                RETURNING id, slot_id, student_id, status, created_at, cancelled_at, cancel_reason
                """,
                (booking_id,),
            )
            updated = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
    return Response(updated)


@api_view(["GET"])
def booking_notifications(request, bookingId):
    booking_id = positive_id(bookingId, "bookingId")
    booking = _booking_with_access(booking_id)
    _require_booking_access(request.user, booking)
    return Response(
        paginated(
            request,
            """
            SELECT id, user_id, booking_id, type, sent_at, status, error_message
            FROM notifications WHERE booking_id = %s
            ORDER BY sent_at DESC NULLS LAST, id DESC
            """,
            "SELECT COUNT(*) AS total FROM notifications WHERE booking_id = %s",
            (booking_id,),
        )
    )
