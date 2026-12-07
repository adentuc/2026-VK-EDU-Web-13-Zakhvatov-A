# AskSpace — ДЗ5

## Запуск через Docker

```sh
cp .env.example .env.docker
# Задать POSTGRES_PASSWORD, DJANGO_SECRET_KEY и два ключа Centrifugo в .env.docker
# Для WebSocket ключ должен иметь не менее 32 символов
docker compose up --build
```

Сайт — http://localhost:8000, письма — http://localhost:1080 (MailDev). Для наполнения базы: `docker compose exec web python manage.py fill_db 20`.

Для локального запуска создать `.env.local` на основе `.env.example`. Нужны PostgreSQL с UTF-8-локалью (`en_US.UTF-8` или `ru_RU.UTF-8`), Redis, SMTP и Centrifugo (запускать с `centrifugo.json` и ключами из окружения). Запустить Django и процессы Celery в отдельных терминалах:

```sh
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
celery -A application worker --loglevel=INFO
celery -A application beat --loglevel=INFO
```

Сервисы Redis используют разные номера баз для кеша, брокера и RedBeat. Боковая колонка обновляется каждые пять минут. При промахе кеша сайт читает данные из PostgreSQL и сохраняет их в Redis.

После сохранения ответа worker уведомляет автора вопроса по почте и публикует событие в Centrifugo. Для проверки открыть один вопрос в двух окнах, отправить ответ из одного и посмотреть обновление во втором. На первой странице новый ответ виден сразу. На остальных появляется уведомление.

Поиск по заголовку и тексту использует полнотекстовый индекс GIN в PostgreSQL. Подсказки запрашиваются через 300 мс после паузы ввода.

Тесты: `python manage.py test`. Для них нужен PostgreSQL с правом создания тестовой базы.
