-- ============================================================================
-- BookingForStudents: три учебных опыта с COMMIT, ROLLBACK и CHECK
-- PostgreSQL 16+
-- Перед запуском выполните 01_prepare_demo.sql.
-- Команды специально оставлены в одном сценарии: psql по умолчанию продолжает
-- выполнение после ожидаемых SQL-ошибок, а последующий ROLLBACK завершает
-- соответствующую аварийную транзакцию.
-- ============================================================================

\echo '=== Исходные балансы ==='
SELECT u.email, a.balance
FROM accounts a
JOIN users u ON u.id = a.user_id
WHERE u.email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ORDER BY u.email;

\echo '=== Опыт 1. Успешный перевод 200.00 и COMMIT ==='
BEGIN;

UPDATE accounts a
SET balance = a.balance - 200.00,
    updated_at = CURRENT_TIMESTAMP
FROM users u
WHERE a.user_id = u.id
  AND u.email = 'tx-demo-student-a@bookingforstudents.local'
RETURNING u.email, a.balance AS balance_after_debit;

UPDATE accounts a
SET balance = a.balance + 200.00,
    updated_at = CURRENT_TIMESTAMP
FROM users u
WHERE a.user_id = u.id
  AND u.email = 'tx-demo-student-b@bookingforstudents.local'
RETURNING u.email, a.balance AS balance_after_credit;

COMMIT;

\echo 'Проверка после COMMIT: ожидаются 800.00 и 700.00'
SELECT u.email, a.balance
FROM accounts a
JOIN users u ON u.id = a.user_id
WHERE u.email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ORDER BY u.email;

\echo '=== Опыт 2. Искусственная ошибка после двух UPDATE и ROLLBACK ==='
BEGIN;

UPDATE accounts a
SET balance = a.balance - 100.00,
    updated_at = CURRENT_TIMESTAMP
FROM users u
WHERE a.user_id = u.id
  AND u.email = 'tx-demo-student-a@bookingforstudents.local';

UPDATE accounts a
SET balance = a.balance + 100.00,
    updated_at = CURRENT_TIMESTAMP
FROM users u
WHERE a.user_id = u.id
  AND u.email = 'tx-demo-student-b@bookingforstudents.local';

-- Ожидаемая ошибка: UNIQUE (user_id), поскольку счёт студента A уже существует.
-- После неё PostgreSQL переводит транзакцию в состояние aborted.
INSERT INTO accounts (user_id, balance)
SELECT id, 0.00
FROM users
WHERE email = 'tx-demo-student-a@bookingforstudents.local';

-- Обязательный явный откат всех трёх действий, включая оба UPDATE.
ROLLBACK;

\echo 'Проверка после ROLLBACK: балансы должны остаться 800.00 и 700.00'
SELECT u.email, a.balance
FROM accounts a
JOIN users u ON u.id = a.user_id
WHERE u.email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ORDER BY u.email;

\echo '=== Опыт 3. Перевод больше остатка: срабатывает CHECK ==='
BEGIN;

-- У студента A осталось 800.00. Попытка списать 2 000.00
-- нарушает chk_accounts_balance_nonnegative (balance >= 0).
UPDATE accounts a
SET balance = a.balance - 2000.00,
    updated_at = CURRENT_TIMESTAMP
FROM users u
WHERE a.user_id = u.id
  AND u.email = 'tx-demo-student-a@bookingforstudents.local';

-- После CHECK violation транзакция aborted, поэтому выполняем ROLLBACK.
ROLLBACK;

\echo 'Проверка после нарушения CHECK: балансы должны остаться 800.00 и 700.00'
SELECT u.email, a.balance
FROM accounts a
JOIN users u ON u.id = a.user_id
WHERE u.email IN (
    'tx-demo-student-a@bookingforstudents.local',
    'tx-demo-student-b@bookingforstudents.local'
)
ORDER BY u.email;
