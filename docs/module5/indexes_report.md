# Обоснование индексов BookingForStudents

Индексы выбраны по фактическим запросам из `docs/database/queries.sql`.
В `0004_add_query_indexes` набор первоначальных одиночных индексов заменён
на целевые составные индексы там, где запрос использует несколько условий
или сортировку.

| Индекс | Столбцы | Обоснование и запрос |
|---|---|---|
| `idx_slots_teacher_starts_at` | `slots(teacher_id, starts_at DESC)` | Расписание преподавателя: `queries.sql` 6.2 фильтрует слоты по `teacher_id` и сортирует по `starts_at DESC`. Первый столбец также помогает при проверке FK преподавателя. |
| `idx_slots_status_starts_at` | `slots(status, starts_at)` | Список будущих опубликованных слотов: запрос 2.1 фильтрует по `status` и `starts_at`, затем сортирует по времени. Левый префикс также поддерживает фильтрацию только по статусу, как в запросе 6.1. |
| `idx_bookings_student` | `bookings(student_id)` | Список записей студента: запрос 3.3 фильтрует по `student_id`; индекс также ускоряет проверку FK при удалении пользователя. |
| `idx_bookings_slot_status_created` | `bookings(slot_id, status, created_at)` | Запрос 3.2 выбирает активные записи слота и сортирует по времени создания; запрос 3.6 считает активные записи по слоту. Поддерживает FK по ведущему `slot_id`. |
| `idx_waitlist_slot_position` | `waitlist(slot_id, position)` | Запрос 4.2 показывает очередь слота в порядке FIFO; запрос 4.1 ищет максимальную позицию для слота. |
| `idx_waitlist_slot_status_position` | `waitlist(slot_id, status, position)` | Запрос 4.3 ищет первую ожидающую запись слота (`status = 'waiting'`) в порядке позиции. |
| `idx_waitlist_student` | `waitlist(student_id)` | Поддерживает проверку FK и каскадное удаление записей листа ожидания при удалении студента. Уникальный индекс `(slot_id, student_id)` не индексирует `student_id` как первый столбец. |
| `idx_notifications_user_sent_at` | `notifications(user_id, sent_at DESC NULLS LAST)` | История уведомлений пользователя: запрос 5.4 фильтрует по `user_id` и сортирует по `sent_at DESC NULLS LAST`. Ведущий столбец поддерживает FK по `user_id`. |
| `idx_notifications_booking` | `notifications(booking_id)` | Поддерживает JOIN и проверку FK `booking_id`; при удалении бронирования PostgreSQL должен найти связанные уведомления для `ON DELETE SET NULL`. |

Первичные ключи и ограничения `UNIQUE` создают собственные индексы PostgreSQL.
Поэтому отдельные одиночные индексы только по `bookings.slot_id` и
`waitlist.slot_id` не оставлены: их левый префикс уже покрывает уникальный
индекс `(slot_id, student_id)`. Ограничение `EXCLUDE` по аудитории и диапазону
времени создаёт необходимый GiST-индекс автоматически.
