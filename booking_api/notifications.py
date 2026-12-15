from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from booking_api.db import fetch_one, paginated, positive_id
from booking_api.exceptions import UnprocessableEntity


@api_view(["GET"])
def notification_collection(request):
    conditions = ["user_id = %s"]
    params = [request.user.id]
    notification_status = request.query_params.get("status")
    if notification_status:
        if notification_status not in ("pending", "sent", "failed"):
            raise UnprocessableEntity({"status": ["Недопустимый статус уведомления."]})
        conditions.append("status = %s")
        params.append(notification_status)
    notification_type = request.query_params.get("type")
    if notification_type:
        if notification_type not in (
            "booking_confirmed",
            "booking_cancelled",
            "reminder",
            "waitlist_promoted",
        ):
            raise UnprocessableEntity({"type": ["Недопустимый тип уведомления."]})
        conditions.append("type = %s")
        params.append(notification_type)
    where = " WHERE " + " AND ".join(conditions)
    return Response(
        paginated(
            request,
            f"""
            SELECT id, user_id, booking_id, type, sent_at, status, error_message
            FROM notifications{where}
            ORDER BY sent_at DESC NULLS LAST, id DESC
            """,
            f"SELECT COUNT(*) AS total FROM notifications{where}",
            tuple(params),
        )
    )


@api_view(["GET"])
def notification_detail(request, notificationId):
    notification_id = positive_id(notificationId, "notificationId")
    row = fetch_one(
        """
        SELECT id, user_id, booking_id, type, sent_at, status, error_message
        FROM notifications WHERE id = %s
        """,
        (notification_id,),
    )
    if row is None:
        raise NotFound("Уведомление не найдено.")
    if request.user.role != "admin" and row["user_id"] != request.user.id:
        raise PermissionDenied("Уведомление доступно только его владельцу или администратору.")
    return Response(row)
