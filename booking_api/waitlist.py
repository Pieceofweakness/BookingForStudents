from django.db import connection, transaction
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from booking_api.db import fetch_one, idempotent_response, paginated, positive_id, validate_serializer
from booking_api.exceptions import Conflict, UnprocessableEntity
from booking_api.serializers import WaitlistCreateSerializer


WAITLIST_COLUMNS = "id, slot_id, student_id, position, status, created_at, notified_at"
WAITLIST_COLUMNS_QUALIFIED = (
    "w.id, w.slot_id, w.student_id, w.position, w.status, w.created_at, w.notified_at"
)


def _waitlist_with_access(waitlist_id):
    row = fetch_one(
        f"""
        SELECT {WAITLIST_COLUMNS_QUALIFIED}, s.teacher_id
        FROM waitlist w JOIN slots s ON s.id = w.slot_id
        WHERE w.id = %s
        """,
        (waitlist_id,),
    )
    if row is None:
        raise NotFound("Запись листа ожидания не найдена.")
    return row


def _require_waitlist_access(user, entry):
    if (
        user.role != "admin"
        and user.id != entry["student_id"]
        and user.id != entry["teacher_id"]
    ):
        raise PermissionDenied("Запись доступна только студенту, преподавателю слота или администратору.")


@api_view(["GET", "POST"])
def waitlist_collection(request):
    if request.method == "POST":
        if request.user.role != "student":
            raise PermissionDenied("В лист ожидания могут встать только студенты.")
        data = validate_serializer(WaitlistCreateSerializer(data=request.data))
        slot_id = data["slot_id"]

        def join():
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
                        raise Conflict("Встать в очередь можно только на опубликованное мероприятие.")
                    cursor.execute(
                        """
                        SELECT COUNT(*) FROM bookings
                        WHERE slot_id = %s AND status = 'active'
                        """,
                        (slot_id,),
                    )
                    if cursor.fetchone()[0] < slot[2]:
                        raise Conflict("В мероприятии ещё есть свободные места.")
                    cursor.execute(
                        """
                        SELECT id FROM bookings
                        WHERE slot_id = %s AND student_id = %s AND status = 'active'
                        """,
                        (slot_id, request.user.id),
                    )
                    if cursor.fetchone() is not None:
                        raise Conflict("Студент уже записан на это мероприятие.")
                    cursor.execute(
                        "SELECT COALESCE(MAX(position), 0) + 1 FROM waitlist WHERE slot_id = %s",
                        (slot_id,),
                    )
                    position = cursor.fetchone()[0]
                    cursor.execute(
                        f"""
                        INSERT INTO waitlist (slot_id, student_id, position, status)
                        VALUES (%s, %s, %s, 'waiting')
                        RETURNING {WAITLIST_COLUMNS}
                        """,
                        (slot_id, request.user.id, position),
                    )
                    row = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
            return Response(row, status=status.HTTP_201_CREATED)

        return idempotent_response(request, "joinWaitlist", join)

    conditions = []
    params = []
    if request.user.role == "student":
        conditions.append("w.student_id = %s")
        params.append(request.user.id)
    elif request.user.role == "teacher":
        conditions.append("s.teacher_id = %s")
        params.append(request.user.id)
    for query_name, column in (("slot_id", "w.slot_id"), ("student_id", "w.student_id")):
        value = request.query_params.get(query_name)
        if value:
            conditions.append(f"{column} = %s")
            params.append(positive_id(value, query_name))
    entry_status = request.query_params.get("status")
    if entry_status:
        if entry_status not in ("waiting", "notified", "converted", "expired"):
            raise UnprocessableEntity({"status": ["Недопустимый статус очереди."]})
        conditions.append("w.status = %s")
        params.append(entry_status)
    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    return Response(
        paginated(
            request,
            f"""
            SELECT {WAITLIST_COLUMNS_QUALIFIED} FROM waitlist w
            JOIN slots s ON s.id = w.slot_id{where}
            ORDER BY w.created_at DESC, w.id DESC
            """,
            f"SELECT COUNT(*) AS total FROM waitlist w JOIN slots s ON s.id = w.slot_id{where}",
            tuple(params),
        )
    )


@api_view(["GET", "DELETE"])
def waitlist_detail(request, waitlistId):
    waitlist_id = positive_id(waitlistId, "waitlistId")
    entry = _waitlist_with_access(waitlist_id)
    _require_waitlist_access(request.user, entry)
    if request.method == "GET":
        return Response({key: value for key, value in entry.items() if key != "teacher_id"})
    if entry["status"] != "waiting":
        raise Conflict("Удалить можно только запись в состоянии waiting.")
    if request.user.role != "admin" and request.user.id != entry["student_id"]:
        raise PermissionDenied("Удалить запись может её владелец или администратор.")
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM waitlist WHERE id = %s", (waitlist_id,))
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def convert_waitlist_entry(request, waitlistId):
    if request.user.role != "admin":
        raise PermissionDenied("Системный переход доступен администраторам.")
    waitlist_id = positive_id(waitlistId, "waitlistId")
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT w.id, w.slot_id, w.student_id, w.status,
                       s.status, s.capacity
                FROM waitlist w JOIN slots s ON s.id = w.slot_id
                WHERE w.id = %s
                FOR UPDATE OF w, s
                """,
                (waitlist_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise NotFound("Запись листа ожидания не найдена.")
            _, slot_id, student_id, entry_status, slot_status, capacity = row
            if entry_status not in ("waiting", "notified"):
                raise Conflict("Преобразовать можно только активную запись очереди.")
            if slot_status != "published":
                raise Conflict("Нельзя преобразовать очередь для закрытого мероприятия.")
            cursor.execute(
                """
                SELECT COUNT(*) FROM bookings
                WHERE slot_id = %s AND status = 'active'
                """,
                (slot_id,),
            )
            if cursor.fetchone()[0] >= capacity:
                raise Conflict("Для преобразования записи нет свободного места.")
            cursor.execute(
                """
                INSERT INTO bookings (slot_id, student_id, status)
                VALUES (%s, %s, 'active')
                RETURNING id, slot_id, student_id, status, created_at, cancelled_at, cancel_reason
                """,
                (slot_id, student_id),
            )
            booking = dict(zip([column[0] for column in cursor.description], cursor.fetchone()))
            cursor.execute(
                "UPDATE waitlist SET status = 'converted' WHERE id = %s",
                (waitlist_id,),
            )
            cursor.execute(
                """
                INSERT INTO notifications (user_id, booking_id, type, status)
                VALUES (%s, %s, 'booking_confirmed', 'pending')
                """,
                (student_id, booking["id"]),
            )
    return Response(booking)


@api_view(["POST"])
def expire_waitlist_entry(request, waitlistId):
    if request.user.role != "admin":
        raise PermissionDenied("Системный переход доступен администраторам.")
    waitlist_id = positive_id(waitlistId, "waitlistId")
    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            UPDATE waitlist SET status = 'expired'
            WHERE id = %s AND status IN ('waiting', 'notified')
            RETURNING {WAITLIST_COLUMNS}
            """,
            (waitlist_id,),
        )
        row = cursor.fetchone()
        if row is None:
            if fetch_one("SELECT id FROM waitlist WHERE id = %s", (waitlist_id,)) is None:
                raise NotFound("Запись листа ожидания не найдена.")
            raise Conflict("Завершить можно только активную запись очереди.")
        result = dict(zip([column[0] for column in cursor.description], row))
    return Response(result)
