import csv
import logging

from django.db.models import Count, Avg
from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Lead
from .serializers import (
    LeadListSerializer,
    LeadDetailSerializer,
    LeadUpdateSerializer,
)
from core.pagination import StandardPagination

logger = logging.getLogger(__name__)


class LeadViewSet(viewsets.ModelViewSet):
    """CRUD for leads with AI analysis, export, and stats."""

    queryset = Lead.objects.select_related(
        'company', 'assigned_to'
    ).prefetch_related('outreach_messages__campaign').all()
    pagination_class = StandardPagination
    permission_classes = [IsAuthenticated]

    filterset_fields = {
        'status': ['exact'],
        'priority': ['exact'],
        'assigned_to': ['exact'],
        'score': ['gte', 'lte'],
        'created_at': ['gte', 'lte'],
    }
    search_fields = ['company__name', 'notes', 'score_reason']
    ordering_fields = ['score', 'priority', 'created_at', 'last_contacted_at']
    ordering = ['-score', '-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return LeadListSerializer
        elif self.action in ('partial_update', 'update'):
            return LeadUpdateSerializer
        return LeadDetailSerializer

    @action(detail=True, methods=['post'])
    def analyze(self, request, pk=None):
        """Trigger AI analysis for a single lead."""
        lead = self.get_object()
        from apps.ai_engine.tasks import analyze_lead_task
        task = analyze_lead_task.delay(str(lead.id))
        logger.info(f'Analysis task {task.id} triggered for lead {lead.id}')
        return Response(
            {'task_id': task.id, 'lead_id': str(lead.id), 'status': 'queued'},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=False, methods=['post'], url_path='bulk-analyze')
    def bulk_analyze(self, request):
        """Trigger AI analysis for multiple leads by IDs."""
        lead_ids = request.data.get('lead_ids', [])
        if not lead_ids:
            return Response(
                {'error': 'lead_ids list is required'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from apps.ai_engine.tasks import analyze_lead_task
        from celery import group
        tasks = [analyze_lead_task.s(str(lid)) for lid in lead_ids]
        job = group(tasks)
        result = job.apply_async()
        return Response(
            {'group_task_id': result.id, 'lead_count': len(lead_ids), 'status': 'queued'},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=False, methods=['get'])
    def export(self, request):
        """Export leads to CSV."""
        queryset = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="leads.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Company', 'Website', 'Status', 'Score', 'Priority',
            'Pain Points', 'Assigned To', 'Last Contacted', 'Created At',
        ])
        for lead in queryset.iterator(chunk_size=500):
            writer.writerow([
                lead.id, lead.company.name, lead.company.website,
                lead.status, lead.score, lead.priority,
                ', '.join(lead.pain_points or []),
                str(lead.assigned_to) if lead.assigned_to else '',
                lead.last_contacted_at, lead.created_at,
            ])
        return response

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Return aggregate statistics about leads."""
        total = Lead.objects.count()
        status_counts = (
            Lead.objects.values('status')
            .annotate(count=Count('id'))
            .order_by('status')
        )
        avg_score = Lead.objects.filter(score__isnull=False).aggregate(Avg('score'))
        priority_counts = (
            Lead.objects.values('priority')
            .annotate(count=Count('id'))
            .order_by('priority')
        )
        return Response({
            'total_leads': total,
            'by_status': {item['status']: item['count'] for item in status_counts},
            'by_priority': {item['priority']: item['count'] for item in priority_counts},
            'average_score': avg_score['score__avg'],
        })
