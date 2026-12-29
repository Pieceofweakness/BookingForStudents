from django.conf import settings
from django.shortcuts import redirect
from django.urls import path, re_path
from django.views.static import serve

from booking_api.auth_views import current_user, login, logout, refresh
from booking_api.bookings import (
    attend_booking,
    booking_detail,
    booking_notifications,
    bookings_collection,
    cancel_booking,
)
from booking_api.notifications import notification_collection, notification_detail
from booking_api.slots import (
    cancel_slot,
    complete_slot,
    publish_slot,
    slot_bookings,
    slot_detail,
    slot_waitlist,
    slots_collection,
)
from booking_api.users import UsersCollection, deactivate_user, user_bookings, user_detail, user_notifications
from booking_api.waitlist import convert_waitlist_entry, expire_waitlist_entry, waitlist_collection, waitlist_detail


def login_page(request):
    """Редирект с корня на страницу входа в src/."""
    return redirect("/src/login-page.html")


urlpatterns = [
    path("", login_page, name="login-page"),
    re_path(r"^src/(?P<path>.*)$", serve, {"document_root": settings.BASE_DIR / "src"}),
    re_path(r"^frontend/(?P<path>.*)$", serve, {"document_root": settings.BASE_DIR / "frontend"}),
    path("api/v1/users", UsersCollection.as_view(), name="users"),
    path("api/v1/users/<str:userId>", user_detail, name="user-detail"),
    path("api/v1/users/<str:userId>/deactivate", deactivate_user, name="user-deactivate"),
    path("api/v1/users/<str:userId>/bookings", user_bookings, name="user-bookings"),
    path("api/v1/users/<str:userId>/notifications", user_notifications, name="user-notifications"),
    path("api/v1/auth/login", login, name="auth-login"),
    path("api/v1/auth/refresh", refresh, name="auth-refresh"),
    path("api/v1/auth/logout", logout, name="auth-logout"),
    path("api/v1/auth/me", current_user, name="auth-me"),
    path("api/v1/slots", slots_collection, name="slots"),
    path("api/v1/slots/<str:slotId>", slot_detail, name="slot-detail"),
    path("api/v1/slots/<str:slotId>/publish", publish_slot, name="slot-publish"),
    path("api/v1/slots/<str:slotId>/cancel", cancel_slot, name="slot-cancel"),
    path("api/v1/slots/<str:slotId>/complete", complete_slot, name="slot-complete"),
    path("api/v1/slots/<str:slotId>/bookings", slot_bookings, name="slot-bookings"),
    path("api/v1/slots/<str:slotId>/waitlist", slot_waitlist, name="slot-waitlist"),
    path("api/v1/bookings", bookings_collection, name="bookings"),
    path("api/v1/bookings/<str:bookingId>", booking_detail, name="booking-detail"),
    path("api/v1/bookings/<str:bookingId>/cancel", cancel_booking, name="booking-cancel"),
    path("api/v1/bookings/<str:bookingId>/attend", attend_booking, name="booking-attend"),
    path(
        "api/v1/bookings/<str:bookingId>/notifications",
        booking_notifications,
        name="booking-notifications",
    ),
    path("api/v1/waitlist", waitlist_collection, name="waitlist"),
    path("api/v1/waitlist/<str:waitlistId>", waitlist_detail, name="waitlist-detail"),
    path(
        "api/v1/waitlist/<str:waitlistId>/convert",
        convert_waitlist_entry,
        name="waitlist-convert",
    ),
    path(
        "api/v1/waitlist/<str:waitlistId>/expire",
        expire_waitlist_entry,
        name="waitlist-expire",
    ),
    path("api/v1/notifications", notification_collection, name="notifications"),
    path(
        "api/v1/notifications/<str:notificationId>",
        notification_detail,
        name="notification-detail",
    ),
]
