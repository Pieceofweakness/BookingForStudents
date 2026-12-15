# Перечень ограничений целостности BookingForStudents

## 1. Первичные ключи

Все таблицы имеют `id BIGSERIAL PRIMARY KEY`.
**Правило:** каждая сущность уникально идентифицируется, что обеспечивает ссылочную целостность для FK.

## 2. Внешние ключи

| Ограничение | Поведение при удалении | Правило предметной области |
|---|---|---|
| `slots.teacher_id → users(id)` | CASCADE | Удаление преподавателя делает его слоты бессмысленными. |
| `bookings.slot_id → slots(id)` | CASCADE | Удаление слота аннулирует записи на него. |
| `bookings.student_id → users(id)` | CASCADE | Удаление студента делает его записи бессмысленными. |
| `waitlist.slot_id → slots(id)` | CASCADE | Лист ожидания удалённого слота не нужен. |
| `waitlist.student_id → users(id)` | CASCADE | — |
| `notifications.user_id → users(id)` | CASCADE | Уведомления удалённого пользователя не нужны. |
| `notifications.booking_id → bookings(id)` | SET NULL | История уведомлений сохраняется для аудита. |

## 3. UNIQUE-ограничения

| Ограничение | Правило предметной области |
|---|---|
| `users.email UNIQUE` | Логин уникален: два пользователя не могут иметь один email. |
| `bookings UNIQUE (slot_id, student_id)` | Студент не может записаться на один слот дважды (ФТ 3.2). |
| `waitlist UNIQUE (slot_id, student_id)` | Студент не может стоять в очереди одного слота дважды. |

## 4. CHECK-ограничения

| Ограничение | Правило предметной области |
|---|---|
| `chk_slot_time: ends_at > starts_at` | Мероприятие не может закончиться раньше начала (ФТ 1.2). |
| `capacity > 0` | Вместимость должна быть положительной (ФТ 1.1). |
| `chk_online_url` | Если формат online/hybrid, `online_url` обязателен (ФТ 1.1, 1.3). |
| `chk_recurrence` | Если `is_recurring = TRUE`, `recurrence_rule` обязателен (ФТ 1.1). |

## 5. EXCLUDE-ограничение (двойное бронирование)

| Ограничение | Правило предметной области |
|---|---|
| `excl_slot_location_time` | В одной аудитории (`location`) не могут пересекаться по времени два активных (draft/published) слота. Защищает от двойного бронирования на уровне СУБД. |

## 6. NOT NULL

Критичные поля, без которых сущность не имеет смысла, помечены `NOT NULL`:
`email`, `password_hash`, `full_name`, `role`, `starts_at`, `ends_at`, `capacity`, `slot_id`, `student_id`, `position`, `type` и др.
