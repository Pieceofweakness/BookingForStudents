# Модель ошибок API (RFC 9457 Problem Details)

Все ошибки возвращаются с `Content-Type: application/problem+json`
и телом по стандарту RFC 9457.

## 1. Формат ответа

```json
{
  "type": "https://api.bookingforstudents.local/problems/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "Field 'starts_at' must be in the future",
  "instance": "/api/v1/slots",
  "errors": [
    { "field": "starts_at", "message": "must be in the future" }
  ]
}
```

Поля:

| Поле | Назначение |
|---|---|
| `type` | URI-идентификатор класса ошибки (стабильный, документированный) |
| `title` | Краткое человекочитаемое название класса |
| `status` | HTTP-код (дублирует статус ответа) |
| `detail` | Конкретное описание для данного случая |
| `instance` | URI запроса, где произошла ошибка (опционально) |
| `errors` | Расширение для валидации: массив `{field, message}` |

## 2. Таблица type-URI

| type | status | title |
|---|---|---|
| `.../problems/validation-error` | 400 / 422 | Validation Error |
| `.../problems/unauthorized` | 401 | Unauthorized |
| `.../problems/forbidden` | 403 | Forbidden |
| `.../problems/not-found` | 404 | Not Found |
| `.../problems/conflict` | 409 | Conflict |
| `.../problems/invalid-state-transition` | 409 | Invalid State Transition |
| `.../problems/slot-full` | 422 | Slot Full |

## 3. Коды ответов по операциям

### 3.1 `/users`

| Операция | Успех | Ошибки |
|---|---|---|
| `GET /users` | 200 | 400 (невалидные фильтры), 401, 403 |
| `POST /users` (регистрация) | 201 | 400, 409 (email занят), 422 |
| `GET /users/{id}` | 200 | 401, 403 (чужой профиль), 404 |
| `PATCH /users/{id}` | 200 | 400, 401, 403, 404, 422 |
| `POST /users/{id}/deactivate` | 200 | 401, 403, 404, 409 (уже деактивирован) |
| `GET /users/{id}/bookings` | 200 | 401, 403, 404 |
| `GET /users/{id}/notifications` | 200 | 401, 403, 404 |

### 3.2 `/slots`

| Операция | Успех | Ошибки |
|---|---|---|
| `GET /slots` | 200 | 400 (невалидные фильтры), 401 |
| `POST /slots` | 201 | 400, 401, 403 (не teacher), 422 (пересечение слотов) |
| `GET /slots/{id}` | 200 | 401, 404 |
| `PATCH /slots/{id}` | 200 | 400, 401, 403, 404, 409 (нельзя менять cancelled/completed), 422 |
| `DELETE /slots/{id}` | 204 | 401, 403, 404, 409 (не draft) |
| `POST /slots/{id}/publish` | 200 | 401, 403, 404, 409 (не draft) |
| `POST /slots/{id}/cancel` | 200 | 401, 403, 404, 409 (уже cancelled/completed) |
| `POST /slots/{id}/complete` | 200 | 401, 403, 404, 409 |
| `GET /slots/{id}/bookings` | 200 | 401, 403, 404 |
| `GET /slots/{id}/waitlist` | 200 | 401, 403, 404 |

### 3.3 `/bookings`

| Операция | Успех | Ошибки |
|---|---|---|
| `GET /bookings` | 200 | 400, 401, 403 |
| `POST /bookings` | 201 | 400, 401, 403, 404 (slot не найден), 409 (дубль — `uq_student_slot`), 422 (мест нет → `slot-full`, направить на `/waitlist`) |
| `GET /bookings/{id}` | 200 | 401, 403, 404 |
| `POST /bookings/{id}/cancel` | 200 | 401, 403 (не своя запись), 404, 409 (уже cancelled/attended) |
| `POST /bookings/{id}/attend` | 200 | 401, 403, 404, 409 |
| `GET /bookings/{id}/notifications` | 200 | 401, 403, 404 |

### 3.4 `/waitlist`

| Операция | Успех | Ошибки |
|---|---|---|
| `GET /waitlist` | 200 | 400, 401, 403 |
| `POST /waitlist` | 201 | 400, 401, 403, 404, 409 (дубль — `uq_waitlist_student_slot`), 422 (есть свободные места) |
| `GET /waitlist/{id}` | 200 | 401, 403, 404 |
| `DELETE /waitlist/{id}` | 204 | 401, 403, 404, 409 (не waiting) |
| `POST /waitlist/{id}/convert` | 200 | 401, 403 (системная операция), 404, 409 (не waiting) |
| `POST /waitlist/{id}/expire` | 200 | 401, 403, 404, 409 |

### 3.5 `/notifications`

| Операция | Успех | Ошибки |
|---|---|---|
| `GET /notifications` | 200 | 401, 403 |
| `GET /notifications/{id}` | 200 | 401, 403, 404 |

## 4. Примеры

### 409 — дубль записи (`uq_student_slot`)

```json
{
  "type": "https://api.bookingforstudents.local/problems/conflict",
  "title": "Conflict",
  "status": 409,
  "detail": "Student is already booked for this slot",
  "instance": "/api/v1/bookings"
}
```

### 409 — недопустимый переход состояния

```json
{
  "type": "https://api.bookingforstudents.local/problems/invalid-state-transition",
  "title": "Invalid State Transition",
  "status": 409,
  "detail": "Cannot publish slot in status 'cancelled'",
  "instance": "/api/v1/slots/100/publish"
}
```

### 422 — мест нет

```json
{
  "type": "https://api.bookingforstudents.local/problems/slot-full",
  "title": "Slot Full",
  "status": 422,
  "detail": "Slot 100 has no free seats; join waitlist",
  "instance": "/api/v1/bookings"
}
```
