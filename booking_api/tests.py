import json

from django.contrib.auth.hashers import make_password
from django.db import connection
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


@override_settings(JWT_SECRET_KEY="test-secret-key-with-at-least-thirty-two-bytes")
class BookingApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.teacher_id = self.create_user("teacher-stage3@example.test", "teacher")
        self.student_id = self.create_user("student-stage3@example.test", "student")
        self.other_student_id = self.create_user("student2-stage3@example.test", "student")
        self.admin_id = self.create_user("admin-stage3@example.test", "admin")
        self.teacher_token = self.login("teacher-stage3@example.test")
        self.student_token = self.login("student-stage3@example.test")
        self.other_student_token = self.login("student2-stage3@example.test")
        self.admin_token = self.login("admin-stage3@example.test")

    def create_user(self, email, role):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (email, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (email, make_password("Stage3-test-password"), email.split("@")[0], role),
            )
            return cursor.fetchone()[0]

    def login(self, email):
        response = self.client.post(
            "/api/v1/auth/login",
            {"email": email, "password": "Stage3-test-password"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        return response.data["access_token"]

    def headers(self, token):
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def create_slot(self, capacity=1, key="stage3-slot-key-001"):
        response = self.client.post(
            "/api/v1/slots",
            {
                "title": "Stage 3 integration slot",
                "description": None,
                "starts_at": "2035-01-15T10:00:00Z",
                "ends_at": "2035-01-15T11:00:00Z",
                "location": "Stage 3 test room",
                "format": "offline",
                "capacity": capacity,
                "is_recurring": False,
                "recurrence_rule": None,
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY=key,
            **self.headers(self.teacher_token),
        )
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_jwt_refresh_rotation_and_logout_revoke_session(self):
        response = self.client.post(
            "/api/v1/auth/login",
            {
                "email": "student-stage3@example.test",
                "password": "Stage3-test-password",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        pair = response.data

        current = self.client.get("/api/v1/auth/me", **self.headers(pair["access_token"]))
        self.assertEqual(current.status_code, 200)

        rotated = self.client.post(
            "/api/v1/auth/refresh",
            {"refresh_token": pair["refresh_token"]},
            format="json",
        )
        self.assertEqual(rotated.status_code, 200)
        self.assertNotEqual(pair["refresh_token"], rotated.data["refresh_token"])

        reused = self.client.post(
            "/api/v1/auth/refresh",
            {"refresh_token": pair["refresh_token"]},
            format="json",
        )
        self.assertEqual(reused.status_code, 401)

        logged_out = self.client.post(
            "/api/v1/auth/logout",
            {},
            format="json",
            **self.headers(rotated.data["access_token"]),
        )
        self.assertEqual(logged_out.status_code, 204)
        revoked = self.client.get(
            "/api/v1/auth/me",
            **self.headers(rotated.data["access_token"]),
        )
        self.assertEqual(revoked.status_code, 401)

    def test_validation_authentication_and_role_errors_use_problem_details(self):
        missing_auth = self.client.get("/api/v1/auth/me")
        self.assertEqual(missing_auth.status_code, 401)
        self.assertEqual(missing_auth["Content-Type"], "application/problem+json")

        forbidden = self.client.post(
            "/api/v1/slots",
            {"title": "Student cannot create"},
            format="json",
            **self.headers(self.student_token),
        )
        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(forbidden.data["status"], 403)

        invalid = self.client.post(
            "/api/v1/slots",
            {
                "title": "Invalid time range",
                "starts_at": "2035-01-15T11:00:00Z",
                "ends_at": "2035-01-15T10:00:00Z",
                "format": "offline",
                "capacity": 1,
            },
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(invalid["Content-Type"], "application/problem+json")
        self.assertIn("errors", invalid.data)

        malformed = self.client.generic(
            "POST",
            "/api/v1/auth/login",
            data=b"{",
            content_type="application/json",
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed["Content-Type"], "application/problem+json")

    def test_registration_user_profile_and_deactivation(self):
        registration = self.client.post(
            "/api/v1/users",
            {
                "email": "new-student-stage3@example.test",
                "password": "Stage3-test-password",
                "full_name": "New Stage Student",
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-register-key",
        )
        self.assertEqual(registration.status_code, 201, registration.data)
        self.assertNotIn("password_hash", registration.data)
        self.assertEqual(registration.data["role"], "student")

        token = self.login("new-student-stage3@example.test")
        user_id = registration.data["id"]
        profile = self.client.get(
            f"/api/v1/users/{user_id}",
            **self.headers(token),
        )
        self.assertEqual(profile.status_code, 200)

        updated = self.client.patch(
            f"/api/v1/users/{user_id}",
            data=json.dumps({"full_name": "Updated Stage Student"}),
            content_type="application/merge-patch+json",
            **self.headers(token),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["full_name"], "Updated Stage Student")

        user_list = self.client.get(
            "/api/v1/users?role=student",
            **self.headers(self.admin_token),
        )
        self.assertEqual(user_list.status_code, 200)
        self.assertGreaterEqual(user_list.data["total"], 3)

        deactivated = self.client.post(
            f"/api/v1/users/{user_id}/deactivate",
            {},
            format="json",
            **self.headers(token),
        )
        self.assertEqual(deactivated.status_code, 200)
        self.assertFalse(deactivated.data["is_active"])
        rejected = self.client.get("/api/v1/auth/me", **self.headers(token))
        self.assertEqual(rejected.status_code, 401)

    def test_slot_replace_patch_delete_and_state_transitions(self):
        slot = self.create_slot(key="stage3-slot-lifecycle-001")
        replacement = {
            "title": "Replaced stage 3 slot",
            "description": "Replacement",
            "starts_at": "2035-02-15T10:00:00Z",
            "ends_at": "2035-02-15T11:00:00Z",
            "location": "Replacement room",
            "format": "offline",
            "online_url": None,
            "capacity": 2,
            "is_recurring": False,
            "recurrence_rule": None,
        }
        replaced = self.client.put(
            f"/api/v1/slots/{slot['id']}",
            replacement,
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(replaced.status_code, 200, replaced.data)
        self.assertEqual(replaced.data["title"], replacement["title"])

        patched = self.client.patch(
            f"/api/v1/slots/{slot['id']}",
            data=json.dumps({"location": "Patched room"}),
            content_type="application/merge-patch+json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(patched.status_code, 200, patched.data)
        self.assertEqual(patched.data["location"], "Patched room")

        deleted = self.client.delete(
            f"/api/v1/slots/{slot['id']}",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(deleted.status_code, 204)

        slot = self.create_slot(key="stage3-slot-cancel-001")
        published = self.client.post(
            f"/api/v1/slots/{slot['id']}/publish",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(published.status_code, 200)
        cancelled = self.client.post(
            f"/api/v1/slots/{slot['id']}/cancel",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(cancelled.status_code, 200)
        invalid_transition = self.client.post(
            f"/api/v1/slots/{slot['id']}/cancel",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(invalid_transition.status_code, 409)

    def test_booking_attendance_notifications_and_waitlist_expiry(self):
        slot = self.create_slot(key="stage3-slot-attend-001")
        published = self.client.post(
            f"/api/v1/slots/{slot['id']}/publish",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(published.status_code, 200)
        booking = self.client.post(
            "/api/v1/bookings",
            {"slot_id": slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-attend-booking",
            **self.headers(self.student_token),
        )
        self.assertEqual(booking.status_code, 201)

        teacher_bookings = self.client.get(
            f"/api/v1/slots/{slot['id']}/bookings",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(teacher_bookings.status_code, 200)
        self.assertEqual(teacher_bookings.data["total"], 1)

        attendance = self.client.post(
            f"/api/v1/bookings/{booking.data['id']}/attend",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(attendance.status_code, 200)
        self.assertEqual(attendance.data["status"], "attended")
        completed = self.client.post(
            f"/api/v1/slots/{slot['id']}/complete",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(completed.status_code, 200)

        notifications = self.client.get(
            "/api/v1/notifications",
            **self.headers(self.student_token),
        )
        self.assertEqual(notifications.status_code, 200)
        self.assertGreaterEqual(notifications.data["total"], 1)
        notification = notifications.data["items"][0]
        detail = self.client.get(
            f"/api/v1/notifications/{notification['id']}",
            **self.headers(self.student_token),
        )
        self.assertEqual(detail.status_code, 200)

        waiting_slot = self.create_slot(key="stage3-slot-expire-001")
        self.client.post(
            f"/api/v1/slots/{waiting_slot['id']}/publish",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.client.post(
            "/api/v1/bookings",
            {"slot_id": waiting_slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-expire-booking",
            **self.headers(self.student_token),
        )
        waiting = self.client.post(
            "/api/v1/waitlist",
            {"slot_id": waiting_slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-expire-waitlist",
            **self.headers(self.other_student_token),
        )
        self.assertEqual(waiting.status_code, 201)
        teacher_queue = self.client.get(
            f"/api/v1/slots/{waiting_slot['id']}/waitlist",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(teacher_queue.data["total"], 1)
        expired = self.client.post(
            f"/api/v1/waitlist/{waiting.data['id']}/expire",
            {},
            format="json",
            **self.headers(self.admin_token),
        )
        self.assertEqual(expired.status_code, 200)
        self.assertEqual(expired.data["status"], "expired")

    def test_create_idempotency_booking_waitlist_and_conversion(self):
        slot = self.create_slot()
        repeated_slot = self.client.post(
            "/api/v1/slots",
            {
                "title": "Stage 3 integration slot",
                "description": None,
                "starts_at": "2035-01-15T10:00:00Z",
                "ends_at": "2035-01-15T11:00:00Z",
                "location": "Stage 3 test room",
                "format": "offline",
                "capacity": 1,
                "is_recurring": False,
                "recurrence_rule": None,
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-slot-key-001",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(repeated_slot.status_code, 201)
        self.assertEqual(repeated_slot.data["id"], slot["id"])

        published = self.client.post(
            f"/api/v1/slots/{slot['id']}/publish",
            {},
            format="json",
            **self.headers(self.teacher_token),
        )
        self.assertEqual(published.status_code, 200)
        self.assertEqual(published.data["status"], "published")

        booking = self.client.post(
            "/api/v1/bookings",
            {"slot_id": slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-booking-key-001",
            **self.headers(self.student_token),
        )
        self.assertEqual(booking.status_code, 201, booking.data)
        replay = self.client.post(
            "/api/v1/bookings",
            {"slot_id": slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-booking-key-001",
            **self.headers(self.student_token),
        )
        self.assertEqual(replay.status_code, 201)
        self.assertEqual(replay.data["id"], booking.data["id"])

        waiting = self.client.post(
            "/api/v1/waitlist",
            {"slot_id": slot["id"]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="stage3-waitlist-key",
            **self.headers(self.other_student_token),
        )
        self.assertEqual(waiting.status_code, 201, waiting.data)

        cancelled = self.client.post(
            f"/api/v1/bookings/{booking.data['id']}/cancel",
            {"cancel_reason": "test"},
            format="json",
            **self.headers(self.student_token),
        )
        self.assertEqual(cancelled.status_code, 200)
        queue_item = self.client.get(
            f"/api/v1/waitlist/{waiting.data['id']}",
            **self.headers(self.other_student_token),
        )
        self.assertEqual(queue_item.data["status"], "notified")

        converted = self.client.post(
            f"/api/v1/waitlist/{waiting.data['id']}/convert",
            {},
            format="json",
            **self.headers(self.admin_token),
        )
        self.assertEqual(converted.status_code, 200, converted.data)
        self.assertEqual(converted.data["student_id"], self.other_student_id)
        queue_item = self.client.get(
            f"/api/v1/waitlist/{waiting.data['id']}",
            **self.headers(self.other_student_token),
        )
        self.assertEqual(queue_item.data["status"], "converted")
