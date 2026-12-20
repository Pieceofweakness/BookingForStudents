# API-контракт BookingForStudents

Единственный источник контракта — [`openapi.yaml`](openapi.yaml), OpenAPI 3.0.3.
Ресурсы, операции и переходы состояний взяты из
[`api_resources.md`](../module6/api_resources.md), модель ошибок — из
[`api_errors.md`](../module6/api_errors.md).

## Состав API

| Раздел | Операции |
|---|---|
| Users | список и просмотр пользователей, регистрация, изменение профиля, деактивация, связанные записи и уведомления |
| Authentication | вход, обновление JWT, выход, текущий пользователь |
| Slots | список, создание в статусе `draft`, просмотр, замена (`PUT`), изменение (`PATCH`), удаление черновика и переходы состояния |
| Bookings | список, создание, просмотр, отмена и отметка посещения |
| Waitlist | список и просмотр очереди, добавление, удаление и системные переходы |
| Notifications | список уведомлений и просмотр по идентификатору |

## Контрактные правила

- Версия API: `/api/v1` (префикс включён непосредственно в пути OpenAPI).
- Защищённые операции используют `Authorization: Bearer <JWT>`.
- Access- и refresh-токены описаны в соответствии с ADR о стиле API; access token предназначен для защищённых запросов.
- Роли: `student`, `teacher`, `admin`.
- Создание ресурсов — `POST`; полная замена — `PUT`; частичное изменение — `PATCH`.
- Переходы состояний выполняются отдельными `POST`-операциями, например `/slots/{slotId}/publish`; `status` нельзя менять через `PATCH`.
- Пагинация единая: `?page=1&limit=20`; ответ содержит `items`, `page`, `limit`, `total`.
- Повторные POST-запросы должны дедуплицироваться по `Idempotency-Key`; бизнес-уникальность также обеспечивается ограничениями БД (например, одна запись студента на слот и одна заявка в лист ожидания на слот).
- `401` означает отсутствие/недействительность аутентификации; `403` — пользователь вошёл, но не имеет права.
- Ошибки имеют `Content-Type: application/problem+json` и схему RFC 9457 `Problem`.
- `400` — некорректный синтаксис запроса; `422` — синтаксически корректное тело, не прошедшее валидацию; `409` — конфликт бизнес-состояния.
- Новый слот создаётся в состоянии `draft` и публикуется отдельной операцией. Внешняя отправка email выполняется после фиксации записи в БД, не внутри транзакции.

## Локальная документация и mock-сервер (Docker)

Из корня репозитория выполните:

```bash
docker compose -f docker-compose.api.yml up -d
```

После запуска:

- Swagger UI: <http://localhost:8081>
- Prism mock base URL: <http://localhost:4010/api/v1>
- Contract change history: [`changelog.md`](changelog.md)

Swagger UI initially targets the Prism mock. For a protected request, use
**Authorize** and enter `mock-token` as the bearer value. Select the backend
server only after the backend from stage 3 is running.
- Проверка mock-ответа:

```powershell
curl.exe -H "Authorization: Bearer mock-token" `
  http://localhost:4010/api/v1/slots
```

Для защищённого mock-запроса нужен заголовок `Authorization`; Prism не
проверяет подпись токена. Без заголовка он возвращает описанный в контракте
ответ `401`.

Остановить контейнеры:

```bash
docker compose -f docker-compose.api.yml down
```

Prism формирует ответы по примерам и схемам из `openapi.yaml`. Это mock, а не рабочая бизнес-логика и не подключение к PostgreSQL. Его можно использовать для ранней интеграции frontend и тестирования контрактов до готовности backend.

## Запуск backend API

Установите зависимости и примените миграции из корня репозитория:

```powershell
python -m pip install -r requirements-api.txt
python manage.py migrate
python manage.py runserver 8000
```

Для JWT добавьте в локальный `.env` переменную `JWT_SECRET_KEY` со случайным значением не короче 32 байт. Сгенерировать значение можно командой `python -c "import secrets; print(secrets.token_hex(32))"`. Access token действует 1 час, refresh token — 8 часов и ротируется при обновлении. Не отправляйте заполненный `.env` в репозиторий; в `.env.example` находится только placeholder.

Регистрация через `POST /api/v1/users` всегда создаёт студента. Роли `teacher` и `admin` назначает уполномоченный администратор базы данных; публичной регистрации с повышенными правами нет. Для интерактивной проверки используйте Swagger UI или `curl.exe` с access token из `POST /api/v1/auth/login`.

Проверить API-интеграционные тесты можно командой:

```powershell
python manage.py test booking_api
```

## Валидация спецификации

Проверка спецификации:

```powershell
npx.cmd --yes @redocly/cli lint docs/api/openapi.yaml
```

Ожидаемый результат — завершение команды без ошибок. Альтернативный валидатор:

```bash
npx --yes @stoplight/spectral-cli lint docs/api/openapi.yaml
```

Проверку нужно выполнять в окружении с доступом к npm registry. Не считать
спецификацию проверенной только потому, что YAML-файл открылся в редакторе.

## Правило изменения контракта

Любое изменение URL, метода, параметров, схемы запроса/ответа или кодов ошибок сначала вносится в `docs/api/openapi.yaml`, проверяется валидатором и только затем реализуется в backend. Не допускается скрытое расхождение между OpenAPI и Django REST Framework.

Prism — только mock-сервер: он не выполняет бизнес-операции и не подключается
к PostgreSQL. Рабочие конечные точки запускаются отдельно через Django.
