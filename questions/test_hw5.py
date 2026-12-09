from datetime import timedelta
from unittest.mock import patch

import jwt
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.sidebar import BEST_MEMBERS, POPULAR_TAGS
from core.tasks import refresh_best_members, refresh_popular_tags
from .models import Answer, Question, Tag
from .tasks import email_question_author


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    CENTRIFUGO_CLIENT_TOKEN_HMAC_SECRET_KEY='test-secret-with-at-least-thirty-two-characters',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    SITE_URL='http://localhost:8000',
)
class Homework5Tests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.author = User.objects.create_user('owner', email='owner@example.com')
        self.reader = User.objects.create_user('reader')
        self.question = Question.objects.create(author=self.author, title='Настройка PostgreSQL', text='Проверка индекса', rating=5)

    def test_full_text_search_and_index(self):
        Question.objects.create(author=self.author, title='Другой вопрос', text='Поиск по содержимому на PostgreSQL')
        endpoint = reverse('questions:suggestions')
        self.assertEqual(len(self.client.get(endpoint, {'q': 'postgre'}).json()['results']), 2)
        self.assertEqual(len(self.client.get(endpoint, {'q': 'проверка инд'}).json()['results']), 1)
        self.assertEqual(self.client.get(endpoint, {'q': ':-*'}).json()['results'], [])
        self.assertContains(self.client.get('/', {'q': 'настройка postgres'}), self.question.title)
        with connection.cursor() as cursor:
            cursor.execute('SET LOCAL enable_seqscan = off')
        self.assertIn('question_search_gin', Question.objects.search('postgresql').explain())

    def test_search_matches_russian_word_forms(self):
        question = Question.objects.create(author=self.author, title='Как попросить прощение?', text='Вопрос')
        results = self.client.get(reverse('questions:suggestions'), {'q': 'прощения'}).json()['results']
        self.assertEqual(len(results), 1)
        self.assertContains(self.client.get('/', {'q': 'прощения'}), question.title)

    def test_sidebar_periods_order_cache_and_refresh(self):
        now = timezone.now()
        recent_tag = Tag.objects.create(name='postgresql')
        old_tag = Tag.objects.create(name='old')
        self.question.tags.add(recent_tag)
        old = Question.objects.create(author=self.author, title='Старый', text='Текст', rating=100)
        old.tags.add(old_tag)
        Question.objects.filter(pk=old.pk).update(created=now - timedelta(days=120))
        Answer.objects.create(author=self.reader, question=self.question, text='Ответ', rating=12)
        self.assertIsNone(cache.get(POPULAR_TAGS))
        page = self.client.get('/')
        self.assertContains(page, 'postgresql', html=False)
        self.assertEqual([tag['name'] for tag in cache.get(POPULAR_TAGS)], ['postgresql'])
        self.assertEqual([user['author__username'] for user in cache.get(BEST_MEMBERS)], ['reader', 'owner'])
        with patch('core.context_processors.popular_tags', side_effect=AssertionError('Ожидался кеш')):
            self.assertEqual(self.client.get('/').status_code, 200)
        cache.clear()
        refresh_popular_tags()
        refresh_best_members()
        self.assertEqual(cache.get(POPULAR_TAGS)[0]['name'], 'postgresql')
        self.assertEqual(cache.get(BEST_MEMBERS)[0]['rating'], 12)

    def test_new_answer_enqueues_notifications_after_commit(self):
        self.client.force_login(self.reader)
        with patch('questions.views.queue_answer_notifications') as queue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.question.get_absolute_url(), {'text': 'Новый ответ'})
                queue.assert_not_called()
            answer = Answer.objects.get(question=self.question)
            queue.assert_called_once_with(self.question.pk, answer.pk)
        self.assertRedirects(response, answer.get_absolute_url())
        email_question_author(answer.pk)
        self.assertEqual(mail.outbox[0].to, [self.author.email])
        self.assertIn('http://localhost:8000' + answer.get_absolute_url(), mail.outbox[0].body)

    def test_email_is_skipped_for_own_answer(self):
        answer = Answer.objects.create(author=self.author, question=self.question, text='Дополнение')
        with patch('questions.tasks.send_mail') as send_mail:
            email_question_author(answer.pk)
        send_mail.assert_not_called()

    def test_realtime_token_and_first_answer_fragment(self):
        payload = self.client.get(reverse('questions:realtime_token')).json()
        self.assertEqual(jwt.decode(payload['token'], 'test-secret-with-at-least-thirty-two-characters', algorithms=['HS256'])['sub'], '')
        self.assertContains(self.client.get(self.question.get_absolute_url()), 'Пока нет ни одного ответа')
        answer = Answer.objects.create(author=self.reader, question=self.question, text='Первый ответ')
        url = reverse('questions:live_answer', args=[self.question.pk, answer.pk])
        result = self.client.get(url).json()
        self.assertEqual(result['count'], 1)
        self.assertIn('Первый ответ', result['answers'])
        self.assertNotIn('Пока нет ни одного ответа', result['answers'])
        self.assertEqual(self.client.get(reverse('questions:live_answer', args=[self.question.pk + 1, answer.pk])).status_code, 404)
