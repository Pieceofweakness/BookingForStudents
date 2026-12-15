from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.RunSQL(
            sql=[
                "CREATE TYPE user_role AS ENUM ('student', 'teacher', 'admin')",
                "CREATE TYPE slot_format AS ENUM ('offline', 'online', 'hybrid')",
                "CREATE TYPE slot_status AS ENUM ('draft', 'published', 'cancelled', 'completed')",
                "CREATE TYPE booking_status AS ENUM ('active', 'cancelled', 'attended')",
                "CREATE TYPE waitlist_status AS ENUM ('waiting', 'notified', 'converted', 'expired')",
                """
                CREATE TYPE notification_type AS ENUM (
                    'booking_confirmed',
                    'booking_cancelled',
                    'reminder',
                    'waitlist_promoted'
                )
                """,
                "CREATE TYPE notification_status AS ENUM ('pending', 'sent', 'failed')",
                """
                CREATE TABLE users (
                    id BIGSERIAL PRIMARY KEY,
                    email VARCHAR(255) NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(255) NOT NULL,
                    role user_role NOT NULL DEFAULT 'student',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN NOT NULL DEFAULT TRUE
                )
                """,
                """
                CREATE TABLE slots (
                    id BIGSERIAL PRIMARY KEY,
                    teacher_id BIGINT NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    description TEXT,
                    starts_at TIMESTAMPTZ NOT NULL,
                    ends_at TIMESTAMPTZ NOT NULL,
                    location VARCHAR(255),
                    format slot_format NOT NULL DEFAULT 'offline',
                    online_url VARCHAR(500),
                    capacity INTEGER NOT NULL,
                    is_recurring BOOLEAN NOT NULL DEFAULT FALSE,
                    recurrence_rule VARCHAR(255),
                    status slot_status NOT NULL DEFAULT 'draft',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE bookings (
                    id BIGSERIAL PRIMARY KEY,
                    slot_id BIGINT NOT NULL,
                    student_id BIGINT NOT NULL,
                    status booking_status NOT NULL DEFAULT 'active',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    cancelled_at TIMESTAMPTZ,
                    cancel_reason VARCHAR(500)
                )
                """,
                """
                CREATE TABLE waitlist (
                    id BIGSERIAL PRIMARY KEY,
                    slot_id BIGINT NOT NULL,
                    student_id BIGINT NOT NULL,
                    position INTEGER NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    notified_at TIMESTAMPTZ,
                    status waitlist_status NOT NULL DEFAULT 'waiting'
                )
                """,
                """
                CREATE TABLE notifications (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    booking_id BIGINT,
                    type notification_type NOT NULL,
                    sent_at TIMESTAMPTZ,
                    status notification_status NOT NULL DEFAULT 'pending',
                    error_message TEXT
                )
                """,
            ],
            reverse_sql=[
                "DROP TABLE IF EXISTS notifications",
                "DROP TABLE IF EXISTS waitlist",
                "DROP TABLE IF EXISTS bookings",
                "DROP TABLE IF EXISTS slots",
                "DROP TABLE IF EXISTS users",
                "DROP TYPE IF EXISTS notification_status",
                "DROP TYPE IF EXISTS notification_type",
                "DROP TYPE IF EXISTS waitlist_status",
                "DROP TYPE IF EXISTS booking_status",
                "DROP TYPE IF EXISTS slot_status",
                "DROP TYPE IF EXISTS slot_format",
                "DROP TYPE IF EXISTS user_role",
            ],
        ),
    ]
