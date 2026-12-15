from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("booking_db", "0001_create_tables"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                "ALTER TABLE users ADD CONSTRAINT users_email_key UNIQUE (email)",
                """
                ALTER TABLE slots
                ADD CONSTRAINT slots_teacher_id_fkey
                FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
                """,
                "ALTER TABLE slots ADD CONSTRAINT slots_capacity_check CHECK (capacity > 0)",
                "ALTER TABLE slots ADD CONSTRAINT chk_slot_time CHECK (ends_at > starts_at)",
                """
                ALTER TABLE slots ADD CONSTRAINT chk_online_url CHECK (
                    (format = 'offline' AND online_url IS NULL) OR
                    (format IN ('online', 'hybrid') AND online_url IS NOT NULL)
                )
                """,
                """
                ALTER TABLE slots ADD CONSTRAINT chk_recurrence CHECK (
                    (is_recurring = FALSE AND recurrence_rule IS NULL) OR
                    (is_recurring = TRUE AND recurrence_rule IS NOT NULL)
                )
                """,
                """
                ALTER TABLE bookings
                ADD CONSTRAINT bookings_slot_id_fkey
                FOREIGN KEY (slot_id) REFERENCES slots(id) ON DELETE CASCADE
                """,
                """
                ALTER TABLE bookings
                ADD CONSTRAINT bookings_student_id_fkey
                FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
                """,
                "ALTER TABLE bookings ADD CONSTRAINT uq_student_slot UNIQUE (slot_id, student_id)",
                """
                ALTER TABLE waitlist
                ADD CONSTRAINT waitlist_slot_id_fkey
                FOREIGN KEY (slot_id) REFERENCES slots(id) ON DELETE CASCADE
                """,
                """
                ALTER TABLE waitlist
                ADD CONSTRAINT waitlist_student_id_fkey
                FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
                """,
                """
                ALTER TABLE waitlist
                ADD CONSTRAINT uq_waitlist_student_slot UNIQUE (slot_id, student_id)
                """,
                """
                ALTER TABLE notifications
                ADD CONSTRAINT notifications_user_id_fkey
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                """,
                """
                ALTER TABLE notifications
                ADD CONSTRAINT notifications_booking_id_fkey
                FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE SET NULL
                """,
                "CREATE EXTENSION IF NOT EXISTS btree_gist",
                """
                ALTER TABLE slots ADD CONSTRAINT excl_slot_location_time
                EXCLUDE USING gist (
                    location WITH =,
                    tstzrange(starts_at, ends_at) WITH &&
                )
                WHERE (status IN ('draft', 'published'))
                """,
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
            reverse_sql=[
                "DROP INDEX IF EXISTS idx_notifications_booking",
                "DROP INDEX IF EXISTS idx_notifications_user",
                "DROP INDEX IF EXISTS idx_waitlist_student",
                "DROP INDEX IF EXISTS idx_waitlist_slot",
                "DROP INDEX IF EXISTS idx_bookings_slot",
                "DROP INDEX IF EXISTS idx_bookings_student",
                "DROP INDEX IF EXISTS idx_slots_status",
                "DROP INDEX IF EXISTS idx_slots_starts_at",
                "DROP INDEX IF EXISTS idx_slots_teacher",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS excl_slot_location_time",
                "ALTER TABLE notifications DROP CONSTRAINT IF EXISTS notifications_booking_id_fkey",
                "ALTER TABLE notifications DROP CONSTRAINT IF EXISTS notifications_user_id_fkey",
                "ALTER TABLE waitlist DROP CONSTRAINT IF EXISTS uq_waitlist_student_slot",
                "ALTER TABLE waitlist DROP CONSTRAINT IF EXISTS waitlist_student_id_fkey",
                "ALTER TABLE waitlist DROP CONSTRAINT IF EXISTS waitlist_slot_id_fkey",
                "ALTER TABLE bookings DROP CONSTRAINT IF EXISTS uq_student_slot",
                "ALTER TABLE bookings DROP CONSTRAINT IF EXISTS bookings_student_id_fkey",
                "ALTER TABLE bookings DROP CONSTRAINT IF EXISTS bookings_slot_id_fkey",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS chk_recurrence",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS chk_online_url",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS chk_slot_time",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS slots_capacity_check",
                "ALTER TABLE slots DROP CONSTRAINT IF EXISTS slots_teacher_id_fkey",
                "ALTER TABLE users DROP CONSTRAINT IF EXISTS users_email_key",
                "DROP EXTENSION IF EXISTS btree_gist",
            ],
        ),
    ]
