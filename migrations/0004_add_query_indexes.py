from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("booking_db", "0003_seed_data"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                "DROP INDEX idx_slots_teacher",
                "DROP INDEX idx_slots_starts_at",
                "DROP INDEX idx_slots_status",
                "DROP INDEX idx_bookings_student",
                "DROP INDEX idx_bookings_slot",
                "DROP INDEX idx_waitlist_slot",
                "DROP INDEX idx_waitlist_student",
                "DROP INDEX idx_notifications_user",
                "DROP INDEX idx_notifications_booking",
                "CREATE INDEX idx_slots_teacher_starts_at ON slots(teacher_id, starts_at DESC)",
                "CREATE INDEX idx_slots_status_starts_at ON slots(status, starts_at)",
                "CREATE INDEX idx_bookings_student ON bookings(student_id)",
                """
                CREATE INDEX idx_bookings_slot_status_created
                ON bookings(slot_id, status, created_at)
                """,
                "CREATE INDEX idx_waitlist_slot_position ON waitlist(slot_id, position)",
                """
                CREATE INDEX idx_waitlist_slot_status_position
                ON waitlist(slot_id, status, position)
                """,
                "CREATE INDEX idx_waitlist_student ON waitlist(student_id)",
                """
                CREATE INDEX idx_notifications_user_sent_at
                ON notifications(user_id, sent_at DESC NULLS LAST)
                """,
                "CREATE INDEX idx_notifications_booking ON notifications(booking_id)",
            ],
            reverse_sql=[
                "DROP INDEX IF EXISTS idx_notifications_booking",
                "DROP INDEX IF EXISTS idx_notifications_user_sent_at",
                "DROP INDEX IF EXISTS idx_waitlist_student",
                "DROP INDEX IF EXISTS idx_waitlist_slot_status_position",
                "DROP INDEX IF EXISTS idx_waitlist_slot_position",
                "DROP INDEX IF EXISTS idx_bookings_slot_status_created",
                "DROP INDEX IF EXISTS idx_bookings_student",
                "DROP INDEX IF EXISTS idx_slots_status_starts_at",
                "DROP INDEX IF EXISTS idx_slots_teacher_starts_at",
                "CREATE INDEX idx_slots_teacher ON slots(teacher_id)",
                "CREATE INDEX idx_slots_starts_at ON slots(starts_at)",
                "CREATE INDEX idx_slots_status ON slots(status)",
                "CREATE INDEX idx_bookings_student ON bookings(student_id)",
                "CREATE INDEX idx_bookings_slot ON bookings(slot_id)",
                "CREATE INDEX idx_waitlist_slot ON waitlist(slot_id)",
                "CREATE INDEX idx_waitlist_student ON waitlist(student_id)",
                "CREATE INDEX idx_notifications_user ON notifications(user_id)",
                "CREATE INDEX idx_notifications_booking ON notifications(booking_id)",
            ],
        ),
    ]
