# Словарь данных BookingForStudents

**СУБД:** PostgreSQL
**Нормальная форма:** 3НФ
**Соответствие:** ER-диаграмма `docs/data_diagram/er_diagram.puml` сверена с `database/init.sql` — расхождений нет.

Все моменты времени хранятся с таймзоной (`TIMESTAMPTZ`), чтобы корректно работать при переходах на летнее/зимнее время и для пользователей из разных часовых поясов.

---

## 1. ENUM-типы

| Тип | Значения | Назначение | Обоснование |
|---|---|---|---|
| `user_role` | student, teacher, admin | Роль пользователя | Строгая типизация: нельзя вставить недопустимую роль, быстрая фильтрация. |
| `slot_format` | offline, online, hybrid | Формат мероприятия | То же. |
| `slot_status` | draft, published, cancelled, completed | Жизненный цикл слота | То же. |
| `booking_status` | active, cancelled, attended | Статус записи | То же. |
| `waitlist_status` | waiting, notified, converted, expired | Статус в листе ожидания | То же. |
| `notification_type` | booking_confirmed, booking_cancelled, reminder, waitlist_promoted | Тип уведомления | То же. |
| `notification_status` | pending, sent, failed | Статус отправки | То же. |

---

## 2. Таблица `users`

| Столбец | Тип | Ограничения | Обоснование |
|---|---|---|---|
| `id` | BIGSERIAL | PRIMARY KEY | 64-битный автоинкремент. Хватит на 100k+ пользователей (NFR 4.2). |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Email ≤ 254 символов (RFC 5321). Уникальность = логин. |
| `password_hash` | VARCHAR(255) | NOT NULL | Хеш bcrypt/argon2 фиксированной длины. VARCHAR индексируется быстрее TEXT. |
| `full_name` | VARCHAR(255) | NOT NULL | ФИО — короткая строка. |
| `role` | user_role | NOT NULL, DEFAULT 'student' | ENUM защищает от недопустимых ролей. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Момент создания с таймзоной. |
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Момент обновления. |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | Флаг мягкого удаления / блокировки. |

**Ограничения:** `UNIQUE (email)` — логин уникален (два пользователя не могут иметь один email).

---

## 3. Таблица `slots`

| Столбец | Тип | Ограничения | Обоснование |
|---|---|---|---|
| `id` | BIGSERIAL | PRIMARY KEY | — |
| `teacher_id` | BIGINT | NOT NULL, FK → users(id) ON DELETE CASCADE | Слот без преподавателя бессмыслен. |
| `title` | VARCHAR(255) | NOT NULL | Заголовок — короткая строка. |
| `description` | TEXT | — | Описание может быть длинным. TEXT хранится в TOAST, не замедляя основные запросы. |
| `starts_at` | TIMESTAMPTZ | NOT NULL | Начало с таймзоной. |
| `ends_at` | TIMESTAMPTZ | NOT NULL, CHECK (ends_at > starts_at) | Мероприятие не может закончиться раньше начала (ФТ 1.2). |
| `location` | VARCHAR(255) | — | Аудитория / адрес. |
| `format` | slot_format | NOT NULL, DEFAULT 'offline' | ENUM форматов. |
| `online_url` | VARCHAR(500) | — | URL может быть длиннее обычной строки. |
| `capacity` | INTEGER | NOT NULL, CHECK (capacity > 0) | Вместимость > 0 (ФТ 1.1). |
| `is_recurring` | BOOLEAN | NOT NULL, DEFAULT FALSE | Флаг повторяющегося слота. |
| `recurrence_rule` | VARCHAR(255) | — | Правило повторения (RFC 5545 RRULE). |
| `status` | slot_status | NOT NULL, DEFAULT 'draft' | Жизненный цикл слота. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | — |
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | — |

**Ограничения:**
- `chk_slot_time`: `ends_at > starts_at` — мероприятие не может закончиться раньше начала (ФТ 1.2).
- `capacity > 0` — вместимость положительна (ФТ 1.1).
- `chk_online_url` — online/hybrid требуют `online_url` (ФТ 1.1, 1.3).
- `chk_recurrence` — повторяющийся слот требует `recurrence_rule` (ФТ 1.1).
- `excl_slot_location_time` — в одной аудитории не пересекаются два активных слота.

---

## 4. Таблица `bookings`

| Столбец | Тип | Ограничения | Обоснование |
|---|---|---|---|
| `id` | BIGSERIAL | PRIMARY KEY | — |
| `slot_id` | BIGINT | NOT NULL, FK → slots(id) ON DELETE CASCADE | Запись без слота бессмысленна. |
| `student_id` | BIGINT | NOT NULL, FK → users(id) ON DELETE CASCADE | Запись без студента бессмысленна. |
| `status` | booking_status | NOT NULL, DEFAULT 'active' | Статус записи. |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | Когда записался. |
| `cancelled_at` | TIMESTAMPTZ | — | Когда отменил. |
| `cancel_reason` | VARCHAR(500) | — | Причина отмены — короткая строка. |

**Ограничения:** `UNIQUE (slot_id, student_id)` — студент не может записаться на один слот дважды (ФТ 3.2).

---

## 5. Таблица `waitlist`

| Столбец | Тип | Ограничения | Обоснование |
|---|---|---|---|
| `id` | BIGSERIAL | PRIMARY KEY | — |
| `slot_id` | BIGINT | NOT NULL, FK → slots(id) ON DELETE CASCADE | — |
| `student_id` | BIGINT | NOT NULL, FK → users(id) ON DELETE CASCADE | — |
| `position` | INTEGER | NOT NULL | Позиция в очереди FIFO (ФТ 4.2). |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT CURRENT_TIMESTAMP | — |
| `notified_at` | TIMESTAMPTZ | — | Когда уведомили о повышении. |
| `status` | waitlist_status | NOT NULL, DEFAULT 'waiting' | Статус в очереди. |

**Ограничения:** `UNIQUE (slot_id, student_id)` — студент не может стоять в очереди одного слота дважды.

---

## 6. Таблица `notifications`

| Столбец | Тип | Ограничения | Обоснование |
|---|---|---|---|
| `id` | BIGSERIAL | PRIMARY KEY | — |
| `user_id` | BIGINT | NOT NULL, FK → users(id) ON DELETE CASCADE | — |
| `booking_id` | BIGINT | FK → bookings(id) ON DELETE SET NULL | Уведомление должно сохраниться в истории, даже если запись удалена (аудит). |
| `type` | notification_type | NOT NULL | Тип уведомления. |
| `sent_at` | TIMESTAMPTZ | — | Когда отправлено. |
| `status` | notification_status | NOT NULL, DEFAULT 'pending' | Статус отправки. |
| `error_message` | TEXT | — | Текст ошибки может быть длинным. |

**Ограничения:** `booking_id ON DELETE SET NULL` — история уведомлений сохраняется при удалении записи.

---

## 7. Поведение внешних ключей при удалении

| FK | Поведение | Правило предметной области |
|---|---|---|
| `slots.teacher_id → users(id)` | CASCADE | Удаление преподавателя делает его слоты бессмысленными — очищаем расписание. |
| `bookings.slot_id → slots(id)` | CASCADE | Удаление слота аннулирует все записи на него. |
| `bookings.student_id → users(id)` | CASCADE | Удаление студента делает его записи бессмысленными. |
| `waitlist.slot_id → slots(id)` | CASCADE | Лист ожидания удалённого слота не нужен. |
| `waitlist.student_id → users(id)` | CASCADE | — |
| `notifications.user_id → users(id)` | CASCADE | Уведомления удалённого пользователя не нужны. |
| `notifications.booking_id → bookings(id)` | SET NULL | История уведомлений должна сохраниться для аудита. |
