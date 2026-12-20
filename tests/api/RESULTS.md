# Результаты прогона коллекции Bruno

Дата: 2026-12-20
Окружение: local
Backend: http://localhost:8000/api/v1

## Группа 1 — успешные сценарии
- Register student: 201 ✅
- Login student: 200 ✅
- Get me: 200 ✅
- Login teacher: 200 ✅
- Create slot: 201 ✅
- Publish slot: 200 ✅
- List slots: 200 ✅
- Create booking: 201 ✅
- Cancel booking: 200 ✅

## Группа 2 — ошибки
- Malformed JSON: 400 ✅
- Get missing slot: 404 ✅
- Invalid slot time: 422 ✅
- Unknown field: 422 ✅

## Группа 3 — доступ
- No auth: 401 ✅
- Student creates slot: 403 ✅

## Расхождения с контрактом
Не обнаружено.
