# 2026-VK-EDU-Web-14-Kuznetsov-M

Учебный сайт «Вопросы и ответы» на Django и PostgreSQL. Вопросы можно искать по тегам и просматривать по дате или рейтингу. После регистрации доступны профиль, публикация вопросов и ответов и голосование. Автор вопроса может отметить правильный ответ. Записями также можно управлять в русскоязычной админке.

## Окружение

Для запуска через Compose нужны Docker и Docker Compose. Для локального запуска Django нужен Python 3.14. В обоих вариантах PostgreSQL работает в контейнере.

Скопируйте [`.env.example`](.env.example) в `.env.docker` и задайте свои `POSTGRES_PASSWORD` и `DJANGO_SECRET_KEY`. Для локального запуска создайте `.env.local` с теми же данными подключения, изменив адрес и порт по таблице.

| Где запущен Django | Файл окружения | `DB_HOST` | `DB_PORT` |
| --- | --- | --- | --- |
| В контейнере | `.env.docker` | `db` | `5432` |
| На компьютере | `.env.local` | `127.0.0.1` | `55432` |

Значение `DJANGO_DEBUG=1` включает режим разработки и Debug Toolbar. Реальные файлы окружения исключены из Git.

## Запуск через Docker Compose

```bash
docker compose --env-file .env.docker up --build --wait
docker compose --env-file .env.docker exec web python manage.py migrate
```

Сайт откроется на `http://localhost:8000/`. Данные PostgreSQL сохраняются в томе `postgres_data`, загруженные файлы — в `media_data`.

Для первого входа в админку создайте суперпользователя. Затем откройте `http://localhost:8000/admin/`.

```bash
docker compose --env-file .env.docker exec web python manage.py createsuperuser
```

### Запуск с nginx

Профиль `proxy` подключает nginx для проксирования Django и раздачи `/static/` и `/media/`. После основного запуска выполните:

```bash
docker compose --env-file .env.docker exec web python manage.py collectstatic --noinput
docker compose --env-file .env.docker --profile proxy up -d nginx
```

Откройте `http://localhost:8080/`. Аватары загружаются через форму профиля. Поддерживаются PNG, JPEG и WebP размером до 2 МБ.

## Локальный запуск Django

Если сервис `web` уже запущен через Compose, остановите его командой `docker compose --env-file .env.docker stop web`, чтобы освободить порт 8000. Выполните команды из корня проекта в Bash.

```bash
docker compose --env-file .env.docker up --wait db
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
set -a
source .env.local
set +a
python manage.py migrate
python manage.py runserver
```

Для локального запуска доступны те же адреса. Если нужно создать учётную запись администратора из активированного окружения, выполните `python manage.py createsuperuser`.

## Тестовые данные

```bash
docker compose --env-file .env.docker exec web python manage.py fill_db 10
```

Пустая база подходит для запуска сайта. Команда `fill_db` добавляет демонстрационные записи к существующим. При коэффициенте `ratio` она создаёт `ratio` пользователей с профилями и столько же тегов, `10 × ratio` вопросов, `100 × ratio` ответов и `200 × ratio` голосов. Коэффициент по умолчанию — 10, минимум — 2. Для проверки полного объёма задания использовалось значение `10001` в отдельной базе.

## Проверки

```bash
docker compose --env-file .env.docker exec web python manage.py check
docker compose --env-file .env.docker exec web python manage.py test
```

При локальном запуске выполняйте `python manage.py check` и `python manage.py test` в активированном окружении с загруженным `.env.local`.

На проверочном наборе из 100 010 вопросов, 1 000 100 ответов и 2 000 200 голосов страницы выполняли по 4–5 SQL-запросов. `/hot/` ответил за 1,74 с при целевом времени в 1 с, остальные замеренные страницы уложились в секунду.

## Страницы

- `/` — новые вопросы.
- `/hot/` — популярные вопросы.
- `/tag/<slug>/` — вопросы с выбранным тегом.
- `/question/<id>/` — вопрос и ответы.
- `/ask/` — добавление вопроса.
- `/login/`, `/signup/`, `/profile/` — вход, регистрация и профиль.
- `/logout/` — выход через POST из шапки сайта.
- `/admin/` — административная панель.

Списки показывают по 20 вопросов, страница вопроса — по 30 ответов. Чтобы открыть следующую страницу, используйте ссылки пагинации или параметр `?page=2`.
