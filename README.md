# AskSpace — ДЗ6

## Запуск через Docker

```sh
cp .env.example .env.docker
# Задать POSTGRES_PASSWORD, DJANGO_SECRET_KEY и два ключа Centrifugo в .env.docker
# Для WebSocket ключ должен иметь не менее 32 символов
docker compose up --build
```

Сайт — http://localhost, письма — http://localhost:1080 (MailDev). Для наполнения базы: `docker compose exec web python manage.py fill_db 20`.

Для локального запуска создать `.env.local` на основе `.env.example`. Нужны PostgreSQL с UTF-8-локалью (`en_US.UTF-8` или `ru_RU.UTF-8`), Redis, SMTP и Centrifugo (запускать с `centrifugo.json` и ключами из окружения). Запустить Django, демонстрационный WSGI и Celery в отдельных терминалах. Для Centrifugo в примере используется порт 8001.

```sh
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn -c gunicorn.conf.py
gunicorn -c gunicorn.conf.py --bind 127.0.0.1:8081 wsgi_demo:application
celery -A application worker --loglevel=INFO
celery -A application beat --loglevel=INFO
```

Для локального запуска nginx нужны `nginx` и `envsubst`. Указать `SITE_URL=http://127.0.0.1:18080` и `CENTRIFUGO_WS_URL=ws://127.0.0.1:18080/connection/websocket` в `.env.local` и добавить `http://127.0.0.1:18080` в разрешённые origins локального Centrifugo.

```sh
export NGINX_PORT=127.0.0.1:18080 DJANGO_UPSTREAM=127.0.0.1:8000
export DEMO_UPSTREAM=127.0.0.1:8081 CENTRIFUGO_UPSTREAM=127.0.0.1:8001
envsubst '${DJANGO_UPSTREAM} ${DEMO_UPSTREAM} ${CENTRIFUGO_UPSTREAM} ${NGINX_PORT}' \
    < nginx/nginx.conf.template > /tmp/askspace-nginx.conf
nginx -p "$PWD/" -c /tmp/askspace-nginx.conf
```

## Проверка ДЗ6

В Docker открыть `http://localhost/sample.html`, при локальном запуске — `http://127.0.0.1:18080/sample.html`. Статику и загрузки отдаёт nginx. Остальные запросы он передаёт Gunicorn с двумя воркерами. На `/benchmark-cached/` nginx добавляет заголовок `X-Cache`: первый запрос даёт `MISS`, повторный — `HIT`.

WSGI-приложение без Django выводит параметры строки запроса и формы в виде JSON:

```sh
curl 'http://127.0.0.1:8081/?tag=python&tag=django' --data 'message=hello'
```

Для повторения пяти замеров установить ApacheBench и запустить `sh scripts/benchmark.sh`. Для локального nginx указать `NGINX_URL=http://127.0.0.1:18080`. [Отчёт](docs/benchmark.md) и [вывод ApacheBench](docs/benchmark-ab.txt) лежат в репозитории.

## Функции ДЗ5

Сервисы Redis используют разные номера баз для кеша, брокера и RedBeat. Боковая колонка обновляется каждые пять минут. При промахе кеша сайт читает данные из PostgreSQL и сохраняет их в Redis.

После сохранения ответа worker уведомляет автора вопроса по почте и публикует событие в Centrifugo. Для проверки открыть один вопрос в двух окнах, отправить ответ из одного и посмотреть обновление во втором. На первой странице новый ответ виден сразу. На остальных появляется уведомление.

Поиск по заголовку и тексту использует полнотекстовый индекс GIN в PostgreSQL. Подсказки запрашиваются через 300 мс после паузы ввода.

Тесты: `python manage.py test`. Для них нужен PostgreSQL с правом создания тестовой базы.
