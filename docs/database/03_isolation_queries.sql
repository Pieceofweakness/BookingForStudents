-- ============================================================================
-- BookingForStudents: наблюдения для двух параллельных psql-сессий
-- Выполняйте выделенные блоки по инструкции в README.md. Не запускайте файл
-- целиком в одном терминале: между запросами нужно переключаться на вторую
-- сессию, чтобы увидеть изменение видимости данных.
-- ============================================================================

-- Общий запрос наблюдения. Выполнить в каждой сессии:
SELECT b.id, b.status, b.cancelled_at
FROM bookings b
JOIN slots s ON s.id = b.slot_id
JOIN users teacher ON teacher.id = s.teacher_id
JOIN users student ON student.id = b.student_id
WHERE teacher.email = 'tx-demo-teacher@bookingforstudents.local'
  AND student.email = 'tx-demo-student-a@bookingforstudents.local'
  AND s.title = '[TX LAB] Демонстрация уровней изоляции';

-- ЭКСПЕРИМЕНТ A — READ COMMITTED
-- СЕССИЯ A, шаг A1:
-- BEGIN ISOLATION LEVEL READ COMMITTED;
-- <выполнить общий SELECT: статус active; транзакцию не завершать>
--
-- СЕССИЯ B, шаг B1:
-- BEGIN;
-- UPDATE bookings b
-- SET status = 'cancelled', cancelled_at = CURRENT_TIMESTAMP
-- FROM slots s, users teacher, users student
-- WHERE b.slot_id = s.id
--   AND s.teacher_id = teacher.id
--   AND b.student_id = student.id
--   AND teacher.email = 'tx-demo-teacher@bookingforstudents.local'
--   AND student.email = 'tx-demo-student-a@bookingforstudents.local'
--   AND s.title = '[TX LAB] Демонстрация уровней изоляции';
-- COMMIT;
--
-- СЕССИЯ A, шаг A2:
-- <повторить общий SELECT: статус уже cancelled>
-- COMMIT;
--
-- ЭКСПЕРИМЕНТ B — REPEATABLE READ
-- Сначала в СЕССИИ B восстановить исходный статус:
-- UPDATE bookings b
-- SET status = 'active', cancelled_at = NULL
-- FROM slots s, users teacher, users student
-- WHERE b.slot_id = s.id
--   AND s.teacher_id = teacher.id
--   AND b.student_id = student.id
--   AND teacher.email = 'tx-demo-teacher@bookingforstudents.local'
--   AND student.email = 'tx-demo-student-a@bookingforstudents.local'
--   AND s.title = '[TX LAB] Демонстрация уровней изоляции';
--
-- СЕССИЯ A, шаг A3:
-- BEGIN ISOLATION LEVEL REPEATABLE READ;
-- <общий SELECT: статус active; транзакцию не завершать>
--
-- СЕССИЯ B, шаг B2:
-- BEGIN;
-- <повторить UPDATE из шага B1, чтобы изменить статус на cancelled>
-- COMMIT;
--
-- СЕССИЯ A, шаг A4:
-- <повторить общий SELECT: статус всё ещё active в снимке транзакции A>
-- COMMIT;
-- <выполнить общий SELECT ещё раз: теперь виден cancelled>
--
-- В конце восстановить тестовую запись в состояние active (СЕССИЯ B):
-- UPDATE bookings b
-- SET status = 'active', cancelled_at = NULL, cancel_reason = NULL
-- FROM slots s, users teacher, users student
-- WHERE b.slot_id = s.id
--   AND s.teacher_id = teacher.id
--   AND b.student_id = student.id
--   AND teacher.email = 'tx-demo-teacher@bookingforstudents.local'
--   AND student.email = 'tx-demo-student-a@bookingforstudents.local'
--   AND s.title = '[TX LAB] Демонстрация уровней изоляции';
