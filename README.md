# Consultation Booking Bot

Telegram-бот для записи на консультации с интеграциями Cal.com и Точки Банка.
Требования и границы MVP описаны в [`docs/MVP_SPEC.md`](docs/MVP_SPEC.md).

## Требования

- Python 3.12 или новее.
- Docker и плагин Docker Compose (`docker compose`).
- Локальный тестовый токен Telegram-бота для проверки polling.

## Настройка окружения

Создайте локальный файл `.env` по примеру:

```bash
cp .env.example .env
```

Замените placeholder-значения:

- `POSTGRES_PASSWORD` — локальный пароль PostgreSQL;
- `POSTGRES_PASSWORD` в `DATABASE_URL` и `TEST_DATABASE_URL` — тот же пароль
  (специальные символы должны быть URL-кодированы);
- `TELEGRAM_BOT_TOKEN` — локальный тестовый токен Telegram-бота;
- при необходимости `LOG_LEVEL`.

Файл `.env` не должен попадать в Git. Python не загружает `.env`
автоматически: при локальном запуске переменные нужно экспортировать в
окружение.

`DATABASE_URL` в `.env.example` использует хост `localhost` для запуска
приложений на хосте. В Docker Compose для сервисов `api` и `bot`
`DATABASE_URL` переопределяется на хост `db`, а параметры подключения
берутся из `POSTGRES_*`.

`TEST_DATABASE_URL` должен указывать на отдельную тестовую базу
(`consultation_bot_test`) и отличаться от `DATABASE_URL`.

## Запуск через Docker Compose

Запустите PostgreSQL:

```bash
docker compose up -d db
```

Примените миграции явной командой (API не применяет их при старте):

```bash
docker compose run --rm api alembic upgrade head
```

Запустите API:

```bash
docker compose up -d api
```

Проверьте health endpoint:

```bash
curl http://localhost:8000/health
```

Ожидаемый ответ:

```json
{"status":"ok"}
```

Документация FastAPI доступна по адресу `http://localhost:8000/docs`.

Запуск бота в foreground-режиме:

```bash
docker compose run --rm bot
```

Для запуска в фоне используйте `docker compose up -d bot`, логи — через
`docker compose logs -f bot`.

Остановка сервисов без удаления локальных данных PostgreSQL:

```bash
docker compose down
```

## Локальный запуск без Docker для приложений

Создайте виртуальное окружение и установите зависимости:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Базу данных можно поднять через Docker Compose:

```bash
docker compose up -d db
```

Экспортируйте переменные из `.env` в текущий shell (значения должны быть
совместимы с синтаксисом shell; иначе задайте переменные вручную):

```bash
set -a
source .env
set +a
```

Примените миграции:

```bash
alembic upgrade head
```

Запустите API:

```bash
uvicorn app.api.main:create_app --factory --host 127.0.0.1 --port 8000
```

В другом терминале активируйте окружение, экспортируйте переменные из `.env`
и запустите бота:

```bash
python -m app.bot.main
```

## Миграции

Alembic использует `DATABASE_URL` из окружения. Применяйте миграции явно:

```bash
alembic current
alembic upgrade head
```

В Docker Compose:

```bash
docker compose run --rm api alembic upgrade head
```

Новые ревизии создавайте локально в активированном окружении с заданным
`DATABASE_URL`:

```bash
alembic revision --autogenerate -m "describe change"
```

Каталог `migrations` не монтируется в контейнер, поэтому генерировать файлы
миграций внутри `docker compose run` не следует. Перед применением проверьте
сгенерированную миграцию.

## Тесты

Запуск тестов:

```bash
pytest
```

Без `TEST_DATABASE_URL` выполняются unit-тесты, а интеграционные тесты
PostgreSQL и Alembic пропускаются с явным сообщением.

Для полного прогона создайте отдельную тестовую базу (однократно):

```bash
docker compose up -d db
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" consultation_bot_test'
```

Затем экспортируйте переменные из `.env` и запустите тесты:

```bash
set -a
source .env
set +a
pytest
```

Если `TEST_DATABASE_URL` совпадает с `DATABASE_URL`, интеграционные тесты
завершатся ошибкой.

## Ручная проверка polling

Для проверки нужен локальный тестовый токен Telegram-бота в
`TELEGRAM_BOT_TOKEN` и корректный `DATABASE_URL`.

Локальный запуск:

```bash
source .venv/bin/activate
set -a
source .env
set +a
python -m app.bot.main
```

Или через Docker Compose:

```bash
docker compose run --rm bot
```

Ожидаемое поведение:

1. Процесс подключается к Telegram и остаётся запущенным в режиме polling.
2. На текущем этапе пользовательские хендлеры ещё не добавлены, поэтому бот
   не отвечает на команды и сообщения; проверяется запуск polling и жизненный
   цикл процесса.
3. Остановите процесс сочетанием `Ctrl+C`. Убедитесь, что он завершился без
   traceback и ошибок конфигурации.
4. Проверьте, что токен и пароль базы данных не отображаются в логах.

При неверном или отозванном токене процесс завершится ошибкой Telegram API.
Ручная проверка не входит в автоматические тесты, так как требует реального
обращения к Telegram Bot API.
