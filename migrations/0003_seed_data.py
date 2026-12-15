from django.db import migrations


SEED_SLOT_TITLE = "Базы данных: консультация"
SEED_SLOT_START = "2027-01-15 10:00:00+07"


class Migration(migrations.Migration):
    dependencies = [
        ("booking_db", "0002_add_constraints"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                """
                INSERT INTO users (email, password_hash, full_name, role)
                VALUES
                    ('teacher@booking.local', 'seed-demo-hash', 'Анна Иванова', 'teacher'),
                    ('student1@booking.local', 'seed-demo-hash', 'Иван Петров', 'student'),
                    ('student2@booking.local', 'seed-demo-hash', 'Мария Смирнова', 'student'),
                    ('admin@booking.local', 'seed-demo-hash', 'Администратор Системы', 'admin')
                """,
                f"""
                INSERT INTO slots (
                    teacher_id, title, description, starts_at, ends_at,
                    location, format, capacity, status
                )
                SELECT u.id,
                       '{SEED_SLOT_TITLE}',
                       'Демонстрационный слот для проверки миграций',
                       TIMESTAMPTZ '{SEED_SLOT_START}',
                       TIMESTAMPTZ '2027-01-15 11:00:00+07',
                       'Аудитория 301',
                       'offline',
                       2,
                       'published'
                FROM users u
                WHERE u.email = 'teacher@booking.local'
                """,
                f"""
                INSERT INTO bookings (slot_id, student_id, status)
                SELECT s.id, u.id, 'active'
                FROM slots s
                JOIN users u ON u.email = 'student1@booking.local'
                WHERE s.title = '{SEED_SLOT_TITLE}'
                  AND s.starts_at = TIMESTAMPTZ '{SEED_SLOT_START}'
                """,
                f"""
                INSERT INTO notifications (user_id, booking_id, type, status)
                SELECT b.student_id, b.id, 'booking_confirmed', 'pending'
                FROM bookings b
                JOIN slots s ON s.id = b.slot_id
                WHERE s.title = '{SEED_SLOT_TITLE}'
                  AND s.starts_at = TIMESTAMPTZ '{SEED_SLOT_START}'
                """,
            ],
            reverse_sql=[
                f"""
                DELETE FROM notifications
                WHERE booking_id IN (
                    SELECT b.id
                    FROM bookings b
                    JOIN slots s ON s.id = b.slot_id
                    WHERE s.title = '{SEED_SLOT_TITLE}'
                      AND s.starts_at = TIMESTAMPTZ '{SEED_SLOT_START}'
                )
                """,
                f"""
                DELETE FROM bookings
                WHERE slot_id IN (
                    SELECT id
                    FROM slots
                    WHERE title = '{SEED_SLOT_TITLE}'
                      AND starts_at = TIMESTAMPTZ '{SEED_SLOT_START}'
                )
                """,
                f"""
                DELETE FROM slots
                WHERE title = '{SEED_SLOT_TITLE}'
                  AND starts_at = TIMESTAMPTZ '{SEED_SLOT_START}'
                """,
                """
                DELETE FROM users
                WHERE email IN (
                    'teacher@booking.local',
                    'student1@booking.local',
                    'student2@booking.local',
                    'admin@booking.local'
                )
                """,
            ],
        ),
    ]
