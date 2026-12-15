# Ресурсы API

Документ фиксирует ресурсную модель REST API. Основа — ER-диаграмма
(`docs/data_diagram/er_diagram.puml`): сущности `users`, `slots`, `bookings`,
`waitlist`, `notifications`. Переходы состояний сущностей оформлены
как операции над ресурсами.

## 1. Перечень ресурсов

| Сущность | Ресурс | Жизненный цикл |
|---|---|---|
| `users` | `/api/v1/users` | регистрация → активен → деактивирован (`is_active=false`) |
| `slots` | `/api/v1/slots` | `draft → published → cancelled / completed` |
| `bookings` | `/api/v1/bookings` | `active → cancelled / attended` |
| `waitlist` | `/api/v1/waitlist` | `waiting → notified → converted / expired` |
| `notifications` | `/api/v1/notifications` | `pending → sent / failed` (создаётся системой) |

## 2. Переходы состояний → операции

Переходы, меняющие статус, оформляются как подресурсы-действия
(`POST /{resource}/{id}/{action}`), а не как `PATCH {"status": ...}` —
так явно выражено намерение и проще валидировать допустимость перехода.

| Переход | Операция API | Роль |
|---|---|---|
| `slot: draft → published` | `POST /slots/{id}/publish` | teacher |
| `slot: published → cancelled` | `POST /slots/{id}/cancel` | teacher, admin |
| `slot: published → completed` | `POST /slots/{id}/complete` | teacher, admin, система |
| `booking: active → cancelled` | `POST /bookings/{id}/cancel` | student (своя), teacher, admin |
| `booking: active → attended` | `POST /bookings/{id}/attend` | teacher, admin |
| `waitlist: waiting → converted` | `POST /waitlist/{id}/convert` | система (при освобождении места) |
| `waitlist: waiting → expired` | `POST /waitlist/{id}/expire` | система |
| `user: active → inactive` | `POST /users/{id}/deactivate` | admin, self |

## 3. Операции по ресурсам

### 3.1 `/users`

| Метод | Путь | Назначение | Фильтры / пагинация |
|---|---|---|---|
| GET | `/users` | Список пользователей | `?role=&is_active=&page=&limit=` |
| POST | `/users` | Регистрация | — |
| GET | `/users/{id}` | Профиль | — |
| PATCH | `/users/{id}` | Изменение профиля (self/admin) | — |
| POST | `/users/{id}/deactivate` | Деактивация (`is_active=false`) | — |
| GET | `/users/{id}/bookings` | Записи пользователя | `?status=&page=&limit=` |
| GET | `/users/{id}/notifications` | Уведомления пользователя | `?status=&page=&limit=` |

Физическое `DELETE /users/{id}` не предоставляется: пользователь
деактивируется, история записей сохраняется.

### 3.2 `/slots`

| Метод | Путь | Назначение | Фильтры / пагинация |
|---|---|---|---|
| GET | `/slots` | Список слотов | `?status=&teacher_id=&format=&from=&to=&page=&limit=` |
| POST | `/slots` | Создать слот (teacher) | — |
| GET | `/slots/{id}` | Получить слот | — |
| PATCH | `/slots/{id}` | Изменить слот (только `draft`/`published`) | — |
| DELETE | `/slots/{id}` | Удалить (только `draft`) | — |
| POST | `/slots/{id}/publish` | `draft → published` | — |
| POST | `/slots/{id}/cancel` | `published → cancelled` | — |
| POST | `/slots/{id}/complete` | `published → completed` | — |
| GET | `/slots/{id}/bookings` | Записи на слот | `?status=&page=&limit=` |
| GET | `/slots/{id}/waitlist` | Лист ожидания слота | `?status=&page=&limit=` |

При создании/изменении слота валидируется пересечение по времени и
месту (запрос 6.3 из `queries.sql`).

### 3.3 `/bookings`

| Метод | Путь | Назначение | Фильтры / пагинация |
|---|---|---|---|
| GET | `/bookings` | Список записей | `?slot_id=&student_id=&status=&page=&limit=` |
| POST | `/bookings` | Записать студента на слот | — |
| GET | `/bookings/{id}` | Получить запись | — |
| POST | `/bookings/{id}/cancel` | `active → cancelled` | — |
| POST | `/bookings/{id}/attend` | `active → attended` | — |
| GET | `/bookings/{id}/notifications` | Уведомления по записи | `?page=&limit=` |

`PATCH`/`DELETE` для брони не предоставляются: изменение — только
через переходы состояний. При `POST /bookings`, если мест нет,
возвращается `422 slot-full` с указанием на `/waitlist`.

### 3.4 `/waitlist`

| Метод | Путь | Назначение | Фильтры / пагинация |
|---|---|---|---|
| GET | `/waitlist` | Список очереди | `?slot_id=&student_id=&status=&page=&limit=` |
| POST | `/waitlist` | Встать в очередь | — |
| GET | `/waitlist/{id}` | Получить элемент очереди | — |
| DELETE | `/waitlist/{id}` | Выйти из очереди (только `waiting`) | — |
| POST | `/waitlist/{id}/convert` | `waiting → converted` (системно) | — |
| POST | `/waitlist/{id}/expire` | `waiting → expired` (системно) | — |

Позиция `position` вычисляется БД автоматически
(`COALESCE(MAX(position), 0) + 1`, запрос 4.1 из `queries.sql`).

### 3.5 `/notifications`

| Метод | Путь | Назначение | Фильтры / пагинация |
|---|---|---|---|
| GET | `/notifications` | Список уведомлений (self/admin) | `?type=&status=&page=&limit=` |
| GET | `/notifications/{id}` | Получить уведомление | — |

Создание и изменение уведомлений — только системно (Celery-воркер),
через API не предоставляются.

## 4. Соглашения

- Версионирование: префикс `/api/v1`.
- Формат: JSON, `Content-Type: application/json`.
- Пагинация: `?page=1&limit=20`; ответ:
  `{ "items": [...], "page": 1, "limit": 20, "total": 137 }`.
- Фильтры — только query-параметры, не сегменты пути.
- Аутентификация: JWT (`Authorization: Bearer <token>`).
- Ошибки: RFC 9457, см. [`api_errors.md`](api_errors.md).
- OpenAPI-контракт: [`openapi.yaml`](../api/openapi.yaml).

## 5. Чек-лист соблюдения правил путей

- Существительные во множественном числе: `/users`, `/slots`,
      `/bookings`, `/waitlist`, `/notifications`.
      `waitlist` — собирательное существительное, допустимо;
      альтернатива `/waitlist-entries` отклонена как более громоздкая.
- Идентификатор в пути: `/slots/{id}`, `/bookings/{id}` и т.д.
- Вложенность не глубже двух уровней:
      `/slots/{id}/bookings` — 2 уровня (ок);
      `/users/{id}/notifications` — 2 уровня (ок);
      `/slots/{id}/bookings/{bid}/notifications` — 3 уровня (запрещено,
      заменено на `/bookings/{bid}/notifications`).
- Фильтры — в query-параметрах: `?status=published&teacher_id=5`.
- Пагинация единая: `?page=&limit=`.
- Действия (`/cancel`, `/publish`, `/convert`) — только для
      переходов состояний, не для CRUD.
- `DELETE` не используется для сущностей с историей (`users`,
      `bookings`, `notifications`) — вместо него деактивация/отмена.
