from .sidebar import BEST_MEMBERS, POPULAR_TAGS, best_members, cached_sidebar, popular_tags


def community(request):
    return {
        'popular_tags': cached_sidebar(POPULAR_TAGS, popular_tags),
        'best_members': cached_sidebar(BEST_MEMBERS, best_members),
    }
