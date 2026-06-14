import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """Custom exception handler that logs errors and returns consistent responses."""
    response = exception_handler(exc, context)

    if response is not None:
        error_data = {
            'error': True,
            'detail': response.data,
            'status_code': response.status_code,
        }
        return Response(error_data, status=response.status_code)

    logger.exception(f'Unhandled exception in {context.get("view", None)}: {exc}')
    return Response(
        {
            'error': True,
            'detail': 'An unexpected error occurred.',
            'status_code': status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
