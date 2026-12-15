-- ============================================================================
-- BookingForStudents: подготовка учебных данных для этапа 3
-- PostgreSQL 16+
-- Запускать в БД BookingForStudents после docs/database/init.sql.
-- Скрипт идемпотентен: повторный запуск сбрасывает учебные балансы и запись.
-- ============================================================================

BEGIN;

-- Таблица accounts нужна только для учебного сценария перевода средств.
-- Денежные средства не являются частью предметной области бронирования.
CREATE TABLE IF NOT EXISTS accounts (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    balance NUMERIC(12, 2) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_accounts_balance_nonnegative CHECK (balance >= 0)
);

-- Пользователи, используемые только в лабораторной работе.
INSERT INTO users (email, password_hash, full_name, role)
VALUES
    ('tx-demo-teacher@bookingforstudents.local', 'not-a-real-password-hash', 'Преподаватель лабораторной работы', 'teacher'),
    ('tx-demo-student-a@bookingforstudents.local', 'not-a-real-password-hash', 'Студент A (лабораторная работа)', 'student'),
    ('tx-demo-student-b@bookingforstudents.local', 'not-a-real-password-hash', 'Студент B (лабораторная работа)', 'student')
ON CONFLICT (email) DO UPDATE
SET full_name = EXCLUDED.full_name,
    role = EXCLUDED.role,
    is_active = TRUE;

-- Каждый запуск возвращает учебные балансы к исходным значениям:
-- студент A = 1 000,00; студент B = 500,00.
INSERT INTO accounts (user_id, balance)
SELECT id, CASE email
    WHEN 'tx-demo-student-a@bookingforstudents.local' THEN 1000.00
    WHEN 'tx-demo-student-b@bookingforstudents.local' THEN 500.00
END
FROM users
WHERE email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ON CONFLICT (user_id) DO UPDATE
SET balance = EXCLUDED.balance,
    updated_at = CURRENT_TIMESTAMP;

-- Для опыта изоляции заранее создаём слот и активную запись.
-- Удаляем только предыдущий слот лабораторной работы (не рабочие данные).
DELETE FROM slots
WHERE title = '[TX LAB] Демонстрация уровней изоляции'
  AND teacher_id = (
      SELECT id
      FROM users
      WHERE email = 'tx-demo-teacher@bookingforstudents.local'
  );

INSERT INTO slots (
    teacher_id,
    title,
    description,
    starts_at,
    ends_at,
    location,
    format,
    capacity,
    status
)
SELECT
    id,
    '[TX LAB] Демонстрация уровней изоляции',
    'Служебный слот для лабораторной работы по транзакциям. Не является реальным мероприятием.',
    CURRENT_TIMESTAMP + INTERVAL '7 days',
    CURRENT_TIMESTAMP + INTERVAL '7 days 1 hour',
    'Учебная аудитория',
    'offline',
    10,
    'published'
FROM users
WHERE email = 'tx-demo-teacher@bookingforstudents.local';

INSERT INTO bookings (slot_id, student_id, status)
SELECT s.id, u.id, 'active'
FROM slots s
JOIN users teacher ON teacher.id = s.teacher_id
JOIN users u ON u.email = 'tx-demo-student-a@bookingforstudents.local'
WHERE teacher.email = 'tx-demo-teacher@bookingforstudents.local'
  AND s.title = '[TX LAB] Демонстрация уровней изоляции'
ON CONFLICT (slot_id, student_id) DO UPDATE
SET status = 'active',
    cancelled_at = NULL,
    cancel_reason = NULL;

COMMIT;

-- Контрольная выдача: запишите ID слота и бронирования для отчёта.
SELECT
    s.id AS lab_slot_id,
    b.id AS lab_booking_id,
    b.status AS booking_status,
    s.title AS lab_slot_title
FROM slots s
JOIN users teacher ON teacher.id = s.teacher_id
JOIN bookings b ON b.slot_id = s.id
JOIN users student ON student.id = b.student_id
WHERE teacher.email = 'tx-demo-teacher@bookingforstudents.local'
  AND student.email = 'tx-demo-student-a@bookingforstudents.local'
  AND s.title = '[TX LAB] Демонстрация уровней изоляции';

SELECT u.email, a.balance
FROM accounts a
JOIN users u ON u.id = a.user_id
WHERE u.email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ORDER BY u.email;
