# BookingForStudents

## Краткое описание назначения:
Система предназначена для организации записи студентов на мероприятия, консультации и семинары, проводимые преподавателями. Преподаватель создаёт слоты с указанием темы, даты, времени, места и количества участников, а студенты просматривают доступные слоты и записываются на них. Система решает проблему хаотичной записи через чаты и устные договорённости, обеспечивая прозрачное расписание и автоматический учёт записавшихся

## Список участников:
- Акулов Матвей
- Станкевич Павел
- Моштаров Михаил
- Идрисов Зикрулло

## Ссылка на трекер задач:
https://github.com/Pieceofweakness/BookingForStudents/issues

## Технологический стэк:
- Frontend - HTML, CSS, JavaScript
- Backend - Python, Django Rest Framework (модульный монолит)
- Database - PostgreSQL

## Ссылки в документации

- [Схема текущего процесса](docs/bpmn/as_is.plantuml)

- [Список фукциональных требований](docs/requirements/functional.md)

- [Контекстная диаграмма](docs/architecture/C4_level1.puml)

- [Список нефункциональных требований](docs/requirements/non_functional.md)

- [Журнал архитектурных решений](docs/adr)

- [Выбранный стек и настройки IDE](docs/module4/environment_setup.md)

- [Результат работы линтеров](docs/module4/quality_report.md)

- [Результат прогона тестов (на момент 21.11.26)](docs/module4/test_coverage_report/index.html)

- [Отчет об использовании ИИ для генерации тестов](docs/module4/ai_usage_and_risks.md)

- [Инструкция по резервному копированию](docs/module5/backup_instruction.md)
- [Проверка воспроизводимости миграций](docs/module5/migration_check.md)
- [Обоснование индексов](docs/module5/indexes_report.md)

## Миграции PostgreSQL

Для управления схемой используется Django Migrations, настроенный в `settings.py`.
Конфигурация БД берётся из `.env`; пример находится в `.env.example`.

```powershell
Copy-Item .env.example .env
python -m pip install -r requirements-migrations.txt
docker compose up -d db
python manage.py migrate
python manage.py showmigrations booking_db
```

Файлы миграций находятся в корневом каталоге `migrations/`.
Схему вручную в pgAdmin или DBeaver не изменять.

## API-контракт и mock-сервер

- [OpenAPI 3.0.3](docs/api/openapi.yaml)
- [Инструкция по API, Swagger UI и Prism](docs/api/README.md)
- [Журнал изменений контракта](docs/api/changelog.md)

Запустить локальную документацию и Prism mock из корня репозитория:

```powershell
docker compose -f docker-compose.api.yml up -d
```

- Swagger UI: <http://localhost:8081>
- Prism mock API: <http://localhost:4010/api/v1>

Проверить контракт валидатором:

```powershell
npx.cmd --yes @redocly/cli lint docs/api/openapi.yaml
```

Остановить API-сервисы:

```powershell
docker compose -f docker-compose.api.yml down
```

### Backend API (этап 3)

После копирования настроек из `.env.example` задайте в локальном `.env`
случайный `JWT_SECRET_KEY` длиной не менее 32 байт. Установите зависимости,
примените миграции и запустите Django:

```powershell
python -m pip install -r requirements-api.txt
python manage.py migrate
python manage.py runserver 8000
```

Backend API доступен по адресу <http://localhost:8000/api/v1>. Регистрация
создаёт только студентов; роли преподавателя и администратора назначаются
уполномоченным администратором базы данных. Заполненный `.env` не добавлять в
репозиторий.

## Тестирование API (Bruno)

Коллекция запросов: `tests/api/`.
Результаты прогона: `tests/api/RESULTS.md`.
Окружение `local`: `baseUrl = http://localhost:8000/api/v1`, токены — runtime-переменные.


## Разработка и контроль качества

Для поддержания чистоты кода, единого стиля и предотвращения ошибок в проекте настроены автоматические инструменты проверки.


### 1. Первоначальная настройка
Выполните эти команды один раз после клонирования репозитория:

```
# Установка Python-зависимостей
python -m pip install black isort flake8 pre-commit pytest coverage psycopg2-binary

# Активация Git-хуков (теперь они будут запускаться при каждом коммите)
python -m pre_commit install
```

### 2. Запуск проверок вручную
Перед отправкой кода в репозиторий рекомендуется прогнать проверки локально:
```
# Проверка форматирования (Black)
python -m black --check .

# Автоматическое исправление форматирования
python -m black .

# Линтинг (Flake8)
python -m flake8 .
```

### 3. Запуск тестов и проверка покрытия (Python)
Для запуска тестов база данных должна быть запущена PostgreSQL с примененным init.sql, а так же изменены данные пользователя и пароля в test_queries.py
```
# Запуск тестов
python -m pytest tests/

# Запуск тестов с замером покрытия и генерацией HTML-отчета
python -m coverage run -m pytest tests/
python -m coverage report -m
python -m coverage html
```
HTML отчет о покрытии будет доступен в папке `htmlcov/index.html`.


## Запуск в Docker
См. [docs/module8/deployment_instruction.md](docs/module8/deployment_instruction.md).
Кратко:
```bash
cp .env.example .env   # задать JWT_SECRET_KEY
docker compose up -d --build
```
