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

Gunicorn запускает Django с двумя воркерами. Адрес `http://localhost:8000/` ведёт напрямую в Gunicorn. Для работы со статикой и загруженными файлами запустите профиль `proxy`. Данные PostgreSQL сохраняются в томе `postgres_data`, загруженные файлы — в `media_data`.

Для первого входа в админку создайте суперпользователя. Затем откройте `http://localhost/admin/` через nginx.

```bash
docker compose --env-file .env.docker exec web python manage.py createsuperuser
```

### Запуск с nginx

Профиль `proxy` запускает nginx и отдельное WSGI-приложение. nginx проксирует Django и раздаёт файлы из `/static/`, `/uploads/` и `/media/`. После основного запуска выполните команды из корня проекта.

```bash
docker compose --env-file .env.docker exec web python manage.py collectstatic --noinput
docker compose --env-file .env.docker --profile proxy up -d --build --wait nginx
```

Откройте [форум](http://localhost/) или [пример статического файла](http://localhost/sample.html). Адрес `http://localhost:8080/` также ведёт в nginx. Аватары загружаются через форму профиля. Поддерживаются PNG, JPEG и WebP размером до 2 МБ.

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

## Задание 5

Для полного запуска добавьте в существующий `.env.docker` параметры Redis, Centrifugo и SMTP из `.env.example`. Для `CENTRIFUGO_HTTP_API_KEY` и `CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY` задайте два разных случайных значения. Каждое можно сгенерировать командой `openssl rand -hex 32`. Сохраните прежние параметры PostgreSQL и Django.

```bash
docker compose --env-file .env.docker up -d --wait db redis
docker compose --env-file .env.docker run --rm --build web python manage.py migrate
docker compose --env-file .env.docker up --build --wait
```

- Для проверки через браузер запустите профиль `proxy` по инструкции выше. Форум доступен на [localhost](http://localhost/), тестовые письма — на [localhost:1080](http://localhost:1080/). Centrifugo принимает WebSocket на порту 8001. Официальный клиент Centrifuge JS 5.4.0 хранится в статике проекта. Если запускаете сайт через nginx, повторите `collectstatic`, чтобы прокси получил новые файлы.
- Откройте один вопрос в двух браузерных сессиях и добавьте ответ. На первой странице второй вкладки появится ответ, а на других страницах появится уведомление. В MailDev должно прийти письмо автору вопроса, если у него задан email.
- Начните вводить слово из заголовка или текста вопроса. Подсказки появятся после паузы в 300 мс. Кнопка «Найти» открывает полный список совпадений.
- Рейтинги в боковой колонке обновляются каждые пять минут. Теги ранжируются по числу вопросов за три месяца, участники — по максимальному рейтингу их вопроса или ответа за неделю. При пустом кэше данные сразу читаются из PostgreSQL.
- Логи фоновых процессов можно посмотреть командой `docker compose --env-file .env.docker logs -f worker beat centrifugo`.

## Задание 6

Отдельное WSGI-приложение доступно на [localhost:8081](http://localhost:8081/). Оно показывает параметры строки запроса и поля URL-кодированной POST-формы, включая повторяющиеся значения.

```bash
curl 'http://localhost:8081/?page=2&tag=python&tag=django'
curl --data-urlencode 'name=Анна' 'http://localhost:8081/?page=2'
curl -sS -D - -o /dev/null -H 'Accept-Encoding: gzip' http://localhost/sample.html
```

В ответе на последний запрос ожидаются `Cache-Control: max-age=3600` и `Content-Encoding: gzip`. Для проверки серверного кэша выполните оба запроса подряд с одинаковым URL. Первый запрос для нового значения `run` вернёт `X-Cache-Status: MISS`, следующий — `HIT`.

```bash
cache_url="http://localhost/benchmark/cached/?run=$(date +%s)"
curl -sS -D - -o /dev/null "$cache_url"
curl -sS -D - -o /dev/null "$cache_url"
```

Когда профиль `proxy` работает, запустите пять замеров одной командой. Требуются `ab` (на Ubuntu — `apache2-utils`) и `curl`.

```bash
bash benchmarks/task6.sh
```

[Исходный вывод пяти замеров](benchmarks/task6-ab.txt) · [Методика и сравнение](benchmarks/task6-results.md)
