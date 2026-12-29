# Проверка реакции конвейера на ошибки

## Моделирование отказа

При отправке ветки с конфигурацией конвейера (`feature/ci-pipeline`)
этап статического анализа завершился со статусом ошибки:
`isort` обнаружил нарушение порядка импортов в `booking_api/tests.py`
и переформатировал файл, шаг `lint-and-test` завершился с exit code 1.

Реакция конвейера:
- `lint-and-test` — Failed (isort);
- `build-image` — Skipped (`needs: lint-and-test`);
- слияние в `main` заблокировано правилом защиты ветки
  (Require status checks to pass before merging, Require approvals).

![alt text](image.png)

## Исправление

Локально выполнен `pre-commit run --all-files` (isort/black привели импорты
к единому порядку), изменения закоммичены и отправлены в ветку.
Конвейер перезапущен: `lint-and-test` — Successful, `build-image` — Successful.
Кнопка Merge разблокирована.

![alt text](image-1.png)

## Выявленные проблемы и устранение

- В `.github/workflows/ci.yml` отсутствовал шаг pre-commit — добавлен.
- Не была настроена защита ветки — включено правило Require status checks.
- Имя образа в GHCR содержало заглавные буквы — добавлен шаг приведения
  к нижнему регистру (`${GITHUB_REPOSITORY,,}`).
- В `.env.example` не хватало `WEBHOOK_URL` — добавлена.
- В `README.md` не было инструкции Docker — добавлена со ссылкой на
  `docs/module8/deployment_instruction.md`.
