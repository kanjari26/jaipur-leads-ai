import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from celery.result import AsyncResult

from core.permissions import ScrapeRateLimitMixin
from .tasks import scrape_directory_task

logger = logging.getLogger('scraper')

SCRAPE_SOURCES = ['indiamart', 'justdial']


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def run_scraper(request):
    """Trigger a Celery scrape task for one or more directory sources."""
    limiter = ScrapeRateLimitMixin()
    limiter.check_scrape_rate_limit(request)

    source = request.data.get('source')
    queries = request.data.get('queries', [])

    if not source or not queries:
        return Response(
            {'error': 'source and queries are required'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if source not in SCRAPE_SOURCES:
        return Response(
            {'error': f'Invalid source. Choose from: {SCRAPE_SOURCES}'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not isinstance(queries, list) or len(queries) == 0:
        return Response(
            {'error': 'queries must be a non-empty list'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    task = scrape_directory_task.delay(source, queries)
    logger.info(f'Scrape job started: task_id={task.id}, source={source}, queries={queries}')

    return Response(
        {
            'task_id': task.id,
            'source': source,
            'queries': queries,
            'status': 'queued',
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_list(request):
    """List currently tracked scrape jobs (in-memory, returns recent task IDs)."""
    return Response(
        {'message': 'Use /api/v1/scraper/jobs/{task_id}/ to check specific job status.'},
        status=status.HTTP_200_OK,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_status(request, task_id: str):
    """Check the status of a Celery task by its ID."""
    try:
        result = AsyncResult(task_id)
        response_data = {
            'task_id': task_id,
            'status': result.status,
            'ready': result.ready(),
            'successful': result.successful(),
            'failed': result.failed(),
        }
        if result.ready():
            if result.successful():
                response_data['result'] = result.result
            else:
                response_data['error'] = str(result.result)
        return Response(response_data)
    except Exception as e:
        logger.error(f'Error checking task {task_id}: {e}')
        return Response(
            {'error': f'Could not retrieve task status: {e}'},
            status=status.HTTP_404_NOT_FOUND,
        )
