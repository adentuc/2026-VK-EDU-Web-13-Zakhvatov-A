import logging
from smtplib import SMTPException

import requests
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from kombu.exceptions import OperationalError

from .models import Answer

logger = logging.getLogger(__name__)


@shared_task(ignore_result=True, autoretry_for=(requests.RequestException,), retry_backoff=True, max_retries=3)
def publish_answer(question_id, answer_id):
    response = requests.post(
        f'{settings.CENTRIFUGO_API_URL.rstrip("/")}/publish',
        json={
            'channel': f'question:{question_id}',
            'data': {'answer_id': str(answer_id)},
            'idempotency_key': str(answer_id),
        },
        headers={'X-API-Key': settings.CENTRIFUGO_HTTP_API_KEY}, timeout=5,
    )
    response.raise_for_status()
    if response.json().get('error'):
        raise requests.RequestException('Centrifugo отклонил публикацию ответа.')


@shared_task(ignore_result=True, autoretry_for=(SMTPException, OSError), retry_backoff=True, max_retries=3)
def email_question_author(answer_id):
    answer = Answer.objects.select_related('question__author').filter(pk=answer_id).first()
    if answer is None or answer.author_id == answer.question.author_id or not answer.question.author.email:
        return
    url = settings.SITE_URL + answer.get_absolute_url()
    send_mail('Новый ответ на ваш вопрос', f'На вопрос «{answer.question.title}» добавили ответ.\n\n{url}',
              settings.DEFAULT_FROM_EMAIL, [answer.question.author.email])


def queue_answer_notifications(question_id, answer_id):
    for task, args in ((publish_answer, (question_id, answer_id)), (email_question_author, (answer_id,))):
        try:
            task.apply_async(args=args, retry=False)
        except (OSError, OperationalError):
            logger.exception('Не удалось поставить задачу %s для ответа %s в очередь.', task.name, answer_id)
