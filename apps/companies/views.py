import csv
import logging

from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Company
from .serializers import (
    CompanyListSerializer,
    CompanyDetailSerializer,
    CompanyCreateSerializer,
)
from apps.scraper.tasks import enrich_company_website_task
from core.pagination import StandardPagination, LargePagination

logger = logging.getLogger(__name__)


class CompanyViewSet(viewsets.ModelViewSet):
    """CRUD for companies with filtering, enrichment, and CSV export."""

    queryset = Company.objects.select_related('lead').prefetch_related('contacts').all()
    pagination_class = StandardPagination
    permission_classes = [IsAuthenticated]

    filterset_fields = {
        'city': ['exact', 'icontains'],
        'is_verified': ['exact'],
        'source': ['exact'],
        'created_at': ['gte', 'lte'],
    }
    search_fields = ['name', 'website', 'email', 'description', 'product_categories']
    ordering_fields = ['name', 'created_at', 'updated_at']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return CompanyListSerializer
        elif self.action == 'create':
            return CompanyCreateSerializer
        return CompanyDetailSerializer

    def perform_create(self, serializer):
        serializer.save(raw_data={'created_by': str(self.request.user.id)})

    @action(detail=True, methods=['post'])
    def enrich(self, request, pk=None):
        """Trigger website enrichment for a specific company."""
        company = self.get_object()
        if not company.website:
            return Response(
                {'error': 'Company has no website to enrich'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task = enrich_company_website_task.delay(str(company.id))
        logger.info(f'Enrich task {task.id} triggered for company {company.id}')
        return Response(
            {'task_id': task.id, 'company_id': str(company.id), 'status': 'queued'},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=False, methods=['get'])
    def export(self, request):
        """Export companies to CSV."""
        queryset = self.filter_queryset(self.get_queryset())
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="companies.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Name', 'Website', 'Email', 'Phone', 'City', 'State',
            'Product Categories', 'Source', 'Is Verified', 'Created At',
        ])
        for company in queryset.iterator(chunk_size=500):
            writer.writerow([
                company.id, company.name, company.website, company.email,
                company.phone, company.city, company.state,
                ', '.join(company.product_categories or []),
                company.source, company.is_verified, company.created_at,
            ])
        return response
