# Инструкция по запуску BookingForStudents в Docker

## Требования
- Docker Desktop (или Podman + podman-compose)
- Git

## Переменные окружения
Скопируйте `.env.example` в `.env` и задайте:
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` — доступ к БД;
- `POSTGRES_HOST=db`, `POSTGRES_PORT=5432` — для запуска в Docker;
- `JWT_SECRET_KEY` — случайная строка не короче 32 байт
  (`python -c "import secrets; print(secrets.token_hex(32))"`);
- `DJANGO_ALLOWED_HOSTS` — список хостов через запятую;
- `WEBHOOK_URL` — опционально.

Реальные значения `.env` в репозиторий не добавляются.

## Запуск
```bash
docker compose up -d --build
