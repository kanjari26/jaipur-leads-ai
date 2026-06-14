import logging

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.leads.models import Lead
from apps.outreach.models import OutreachCampaign

logger = logging.getLogger('ai_engine')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def analyze_company(request):
    """Trigger AI analysis for a single company/lead."""
    company_id = request.data.get('company_id')
    if not company_id:
        return Response(
            {'error': 'company_id is required'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        lead = Lead.objects.get(company_id=company_id)
    except Lead.DoesNotExist:
        return Response(
            {'error': 'Lead not found for this company'},
            status=status.HTTP_404_NOT_FOUND,
        )

    from .tasks import analyze_lead_task
    task = analyze_lead_task.delay(str(lead.id))
    return Response(
        {'task_id': task.id, 'lead_id': str(lead.id), 'status': 'queued'},
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_outreach(request):
    """Generate AI outreach for a specific lead and campaign."""
    lead_id = request.data.get('lead_id')
    campaign_id = request.data.get('campaign_id')

    if not lead_id or not campaign_id:
        return Response(
            {'error': 'lead_id and campaign_id are required'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        lead = Lead.objects.get(id=lead_id)
        campaign = OutreachCampaign.objects.get(id=campaign_id)
    except Lead.DoesNotExist:
        return Response({'error': 'Lead not found'}, status=status.HTTP_404_NOT_FOUND)
    except OutreachCampaign.DoesNotExist:
        return Response(
            {'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND
        )

    from .tasks import generate_outreach_task
    task = generate_outreach_task.delay(str(lead.id), str(campaign.id))
    return Response(
        {
            'task_id': task.id,
            'lead_id': lead_id,
            'campaign_id': campaign_id,
            'status': 'queued',
        },
        status=status.HTTP_202_ACCEPTED,
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def batch_analyze(request):
    """Trigger AI analysis for multiple company IDs."""
    company_ids = request.data.get('company_ids', [])
    if not company_ids:
        return Response(
            {'error': 'company_ids list is required'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    from .tasks import analyze_lead_task
    from celery import group

    leads = Lead.objects.filter(company_id__in=company_ids)
    tasks = [analyze_lead_task.s(str(lead.id)) for lead in leads]
    if not tasks:
        return Response(
            {'error': 'No leads found for the given company IDs'},
            status=status.HTTP_404_NOT_FOUND,
        )
    job = group(tasks)
    result = job.apply_async()
    return Response(
        {
            'group_task_id': result.id,
            'lead_count': len(tasks),
            'status': 'queued',
        },
        status=status.HTTP_202_ACCEPTED,
    )
