import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / os.environ.get("ENV_FILE", ".env.local"))
load_dotenv(BASE_DIR / ".env")
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')
INSTALLED_APPS = ['django.contrib.admin', 'django.contrib.messages', 'django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions', 'django.contrib.staticfiles', 'django.contrib.postgres', 'core', 'questions']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.messages.middleware.MessageMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'application.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [BASE_DIR / 'public'], 'APP_DIRS': True, 'OPTIONS': {'context_processors': ['django.template.context_processors.request', 'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages', 'core.context_processors.community']}}]
WSGI_APPLICATION = 'application.wsgi.application'
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': os.environ.get('POSTGRES_DB', 'askspace'),
    'USER': os.environ.get('POSTGRES_USER', 'askspace'),
    'PASSWORD': os.environ.get('POSTGRES_PASSWORD', ''),
    'HOST': os.environ.get('POSTGRES_HOST', '127.0.0.1'),
    'PORT': os.environ.get('POSTGRES_PORT', '5432'),
}}
LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'public' / 'static']
STATIC_ROOT = BASE_DIR / 'static'
MEDIA_URL = '/uploads/'
MEDIA_ROOT = BASE_DIR / 'uploads'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

if DEBUG:
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]
    INTERNAL_IPS = ["127.0.0.1"]

LOGIN_URL = 'core:login'
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

CSRF_FAILURE_VIEW = 'questions.views.csrf_failure'


REDIS_HOST = os.environ.get('REDIS_HOST', '127.0.0.1')
REDIS_PORT = os.environ.get('REDIS_PORT', '6379')
REDIS_CACHE_DB = int(os.environ.get('REDIS_CACHE_DB', '0'))
REDIS_BROKER_DB = int(os.environ.get('REDIS_BROKER_DB', '1'))
REDIS_BEAT_DB = int(os.environ.get('REDIS_BEAT_DB', '2'))
if len({REDIS_CACHE_DB, REDIS_BROKER_DB, REDIS_BEAT_DB}) != 3:
    raise ValueError('Для кеша, брокера и расписания нужны разные базы Redis.')

REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'
CACHES = {'default': {
    'BACKEND': 'django_redis.cache.RedisCache',
    'LOCATION': f'{REDIS_URL}/{REDIS_CACHE_DB}',
    'OPTIONS': {
        'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        'SOCKET_CONNECT_TIMEOUT': 1,
        'SOCKET_TIMEOUT': 1,
    },
    'TIMEOUT': 600,
}}
CELERY_BROKER_URL = f'{REDIS_URL}/{REDIS_BROKER_DB}'
CELERY_RESULT_BACKEND = f'{REDIS_URL}/{REDIS_BEAT_DB}'
CELERY_BEAT_SCHEDULER = 'redbeat.RedBeatScheduler'
CELERY_REDBEAT_REDIS_URL = f'{REDIS_URL}/{REDIS_BEAT_DB}'
CELERY_BROKER_TRANSPORT_OPTIONS = {'max_retries': 0, 'socket_connect_timeout': 1, 'socket_timeout': 1}
CELERY_BEAT_SCHEDULE = {
    'popular-tags': {'task': 'core.tasks.refresh_popular_tags', 'schedule': 300.0},
    'best-members': {'task': 'core.tasks.refresh_best_members', 'schedule': 300.0},
}

CENTRIFUGO_API_URL = os.environ.get('CENTRIFUGO_API_URL', 'http://127.0.0.1:8001/api')
CENTRIFUGO_WS_URL = os.environ.get('CENTRIFUGO_WS_URL', 'ws://localhost:8001/connection/websocket')
CENTRIFUGO_HTTP_API_KEY = os.environ.get('CENTRIFUGO_HTTP_API_KEY', '')
CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY = os.environ.get('CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY', '')
SITE_URL = os.environ.get('SITE_URL', 'http://localhost:8000').rstrip('/')

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', '127.0.0.1')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '1025'))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', '0') == '1'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'askspace@example.com')
