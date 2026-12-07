from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.core.cache import cache
from django.db.models import Count, Max
from django.utils import timezone
from django_redis.exceptions import ConnectionInterrupted
from redis.exceptions import RedisError

from questions.models import Answer, Question, Tag

POPULAR_TAGS = 'sidebar:popular_tags'
BEST_MEMBERS = 'sidebar:best_members'


def popular_tags():
    since = timezone.now() - relativedelta(months=3)
    return list(Tag.objects.filter(questions__created__gte=since)
                .annotate(question_count=Count('questions'))
                .order_by('-question_count', 'name').values('name', 'question_count')[:10])


def best_members():
    since = timezone.now() - timedelta(days=7)
    members = {}
    for model in (Question, Answer):
        leaders = (model.objects.filter(created__gte=since).order_by()
                   .values('author_id', 'author__username').annotate(rating=Max('rating'))
                   .order_by('-rating', 'author_id')[:10])
        for member in leaders:
            current = members.get(member['author_id'])
            if current is None or member['rating'] > current['rating']:
                members[member['author_id']] = member
    return sorted(members.values(), key=lambda member: (-member['rating'], member['author_id']))[:10]


def cached_sidebar(key, compute):
    try:
        value = cache.get(key)
    except (ConnectionInterrupted, RedisError):
        return compute()
    if value is None:
        value = compute()
        try:
            cache.set(key, value)
        except (ConnectionInterrupted, RedisError):
            pass
    return value
