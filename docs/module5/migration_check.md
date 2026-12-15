# Проверка воспроизводимости миграций

## Окружение

- PostgreSQL: 16.16 в Docker Compose.
- Сервис Compose: `db`.
- Порт Docker на Windows: `5433` (локальный PostgreSQL Windows использует `5432`).
- Инструмент миграций: Django Migrations.

Файл `.env` содержит локальные настройки подключения и не должен добавляться
в Git. Для нового рабочего окружения его создают из `.env.example`.

## Проверка на пустой базе

Перед запуском миграций в схеме `public` отсутствовали пользовательские таблицы.
После этого цепочка была применена одной командой:

```powershell
python manage.py migrate --noinput
```

После добавления `0004_add_query_indexes` воспроизводимость повторно проверена
на новой пустой базе. Все четыре миграции применились одной командой:

```text
Operations to perform:
  Apply all migrations: booking_db
Running migrations:
  Applying booking_db.0001_create_tables... OK
  Applying booking_db.0002_add_constraints... OK
  Applying booking_db.0003_seed_data... OK
  Applying booking_db.0004_add_query_indexes... OK
```

Проверка записей о применённых миграциях:

```powershell
python manage.py showmigrations booking_db
```

Результат:

```text
booking_db
 [X] 0001_create_tables
 [X] 0002_add_constraints
 [X] 0003_seed_data
 [X] 0004_add_query_indexes
```

## Проверка структуры и тестовых данных

После всех четырёх миграций проверены таблицы, ограничения и индексы в
PostgreSQL. Количество строк в тестовой базе:

| Таблица | Строк |
|---|---:|
| `users` | 4 |
| `slots` | 1 |
| `bookings` | 1 |
| `waitlist` | 0 |
| `notifications` | 1 |

В `slots` найдены ограничения `chk_slot_time`, `chk_online_url`,
`chk_recurrence`, `slots_capacity_check` и `excl_slot_location_time`.
Также обнаружены внешние ключи и девять целевых индексов, итоговый набор
которых создаётся миграцией `0004`. Обоснование каждого индекса приведено в
[`indexes_report.md`](indexes_report.md).

## Скриншоты для отчёта

Снимки экрана сохранены в `docs/module5/screenshots/`. После добавления
миграции `0004` обновить снимок `showmigrations`, чтобы на нём были отмечены
все четыре миграции, и добавить вывод итогового набора индексов:

1. `01_migrate_success.png` — PowerShell с командой и успешным применением миграций на пустой базе.
2. `02_migrations_applied.png` — обновлённый вывод `showmigrations` со всеми четырьмя отметками `[X]`.
3. `03_seed_data_counts.png.png` — таблицы и количество тестовых записей в pgAdmin или psql.
4. `04_indexes_verified.png` — вывод `pg_indexes` с девятью целевыми индексами.

Не включать `.env` или пароль в скриншоты.
