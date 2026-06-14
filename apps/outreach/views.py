import logging

from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import OutreachCampaign, OutreachMessage
from .serializers import (
    OutreachCampaignListSerializer,
    OutreachCampaignDetailSerializer,
    OutreachCampaignCreateSerializer,
    OutreachMessageListSerializer,
    OutreachMessageDetailSerializer,
    MarkSentSerializer,
)
from core.pagination import StandardPagination

logger = logging.getLogger(__name__)


class OutreachCampaignViewSet(viewsets.ModelViewSet):
    """CRUD for outreach campaigns, with message generation."""

    queryset = OutreachCampaign.objects.prefetch_related('messages').all()
    pagination_class = StandardPagination
    permission_classes = [IsAuthenticated]

    filterset_fields = {
        'status': ['exact'],
        'campaign_type': ['exact'],
        'created_at': ['gte', 'lte'],
    }
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return OutreachCampaignListSerializer
        elif self.action == 'create':
            return OutreachCampaignCreateSerializer
        return OutreachCampaignDetailSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def generate(self, request, pk=None):
        """Generate AI outreach messages for all leads in this campaign."""
        campaign = self.get_object()
        from apps.leads.models import Lead

        if campaign.target_product_categories:
            leads = Lead.objects.filter(
                company__product_categories__overlap=campaign.target_product_categories,
            ).select_related('company')
        else:
            leads = Lead.objects.select_related('company').all()

        from apps.ai_engine.tasks import generate_outreach_task
        from celery import group

        tasks = [
            generate_outreach_task.s(str(lead.id), str(campaign.id))
            for lead in leads
        ]
        if not tasks:
            return Response(
                {'error': 'No leads found matching campaign criteria'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job = group(tasks)
        result = job.apply_async()
        logger.info(
            f'Generation batch for campaign {campaign.id}: '
            f'{len(tasks)} messages queued'
        )
        return Response(
            {
                'group_task_id': result.id,
                'campaign_id': str(campaign.id),
                'message_count': len(tasks),
                'status': 'queued',
            },
            status=status.HTTP_202_ACCEPTED,
        )


class OutreachMessageViewSet(viewsets.ModelViewSet):
    """Read-only viewset for outreach messages with status updates."""

    queryset = OutreachMessage.objects.select_related(
        'lead__company', 'campaign'
    ).all()
    pagination_class = StandardPagination
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    filterset_fields = {
        'status': ['exact'],
        'campaign': ['exact'],
        'lead': ['exact'],
        'created_at': ['gte', 'lte'],
    }
    search_fields = ['subject', 'lead__company__name']
    ordering_fields = ['created_at', 'sent_at', 'status']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return OutreachMessageListSerializer
        return OutreachMessageDetailSerializer

    @action(detail=True, methods=['patch'], url_path='mark-sent')
    def mark_sent(self, request, pk=None):
        """Mark an outreach message as SENT."""
        message = self.get_object()
        serializer = MarkSentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message.status = OutreachMessage.Status.SENT
        message.sent_at = serializer.validated_data.get('sent_at', timezone.now())
        message.save(update_fields=['status', 'sent_at', 'updated_at'])
        logger.info(f'Message {message.id} marked as SENT')
        return Response(OutreachMessageDetailSerializer(message).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def outreach_stats(request):
    """Return campaign and message performance stats."""
    total_campaigns = OutreachCampaign.objects.count()
    total_messages = OutreachMessage.objects.count()
    sent_messages = OutreachMessage.objects.filter(status='SENT').count()
    replied_messages = OutreachMessage.objects.filter(status='REPLIED').count()
    reply_rate = round(
        (replied_messages / sent_messages * 100), 1
    ) if sent_messages > 0 else 0.0
    return Response({
        'total_campaigns': total_campaigns,
        'total_messages': total_messages,
        'sent_messages': sent_messages,
        'replied_messages': replied_messages,
        'reply_rate': reply_rate,
    })
