import time
import logging
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """Log every request with method, path, user, response code, and duration."""

    def process_request(self, request):
        request._start_time = time.time()

    def process_response(self, request, response):
        duration = time.time() - getattr(request, '_start_time', time.time())
        user = getattr(request, 'user', None)
        user_str = str(user) if user and user.is_authenticated else 'anonymous'
        logger.info(
            f'{request.method} {request.path} -> {response.status_code} '
            f'| user={user_str} | duration={duration:.3f}s'
        )
        return response
