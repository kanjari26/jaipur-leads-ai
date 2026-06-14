from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrReadOnly(BasePermission):
    """Allow read-only access to authenticated users, write access to staff only."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_staff


class IsScraperOperator(BasePermission):
    """Allow access only to users with scraper operator permissions."""

    def has_permission(self, request, view):
        return request.user and (
            request.user.is_staff or request.user.has_perm('scraper.run_scraper')
        )


class ScrapeRateLimitMixin:
    """Mixin for rate-limiting scrape requests (max 5 per hour per user)."""

    def check_scrape_rate_limit(self, request):
        from django.core.cache import cache
        user_id = request.user.id
        cache_key = f'scrape_count_{user_id}'
        count = cache.get(cache_key, 0)
        if count >= 5:
            from rest_framework.exceptions import Throttled
            raise Throttled(detail='Max 5 scrape jobs per hour. Try again later.')
        cache.set(cache_key, count + 1, timeout=3600)
