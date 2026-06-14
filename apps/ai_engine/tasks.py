import logging
from celery import shared_task

from .analyzers.company_analyzer import CompanyAnalyzer
from .analyzers.outreach_generator import OutreachGenerator

logger = logging.getLogger('ai_engine')


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def analyze_lead_task(self, lead_id: str) -> dict:
    """Run AI analysis on a lead using the configured LLM."""
    from apps.leads.models import Lead

    try:
        lead = Lead.objects.select_related('company').get(id=lead_id)
    except Lead.DoesNotExist:
        return {'lead_id': lead_id, 'status': 'error', 'error': 'not_found'}

    analyzer = CompanyAnalyzer()
    analysis_result = analyzer.analyze(lead.company)

    lead.score = analysis_result.get('lead_score')
    lead.score_reason = analysis_result.get('score_reason')
    lead.pain_points = analysis_result.get('pain_points', [])
    lead.ai_opportunities = analysis_result.get('ai_opportunities', [])
    lead.status = Lead.Status.ANALYZED
    lead.save(update_fields=[
        'score', 'score_reason', 'pain_points',
        'ai_opportunities', 'status', 'updated_at',
    ])

    logger.info(f'Lead {lead_id} analyzed with score {lead.score}')
    return {'lead_id': lead_id, 'status': 'completed', 'score': lead.score}


@shared_task(bind=True, max_retries=3, default_retry_delay=10)
def generate_outreach_task(self, lead_id: str, campaign_id: str) -> dict:
    """Generate AI-powered outreach message for a lead within a campaign."""
    from apps.leads.models import Lead
    from apps.outreach.models import OutreachCampaign, OutreachMessage

    try:
        lead = Lead.objects.select_related('company').get(id=lead_id)
        campaign = OutreachCampaign.objects.get(id=campaign_id)
    except (Lead.DoesNotExist, OutreachCampaign.DoesNotExist) as e:
        return {'lead_id': lead_id, 'status': 'error', 'error': str(e)}

    generator = OutreachGenerator()
    result = generator.generate(lead, campaign)

    campaign_type = campaign.campaign_type
    if campaign_type == OutreachCampaign.CampaignType.WHATSAPP:
        body = result.get('whatsapp_message', result.get('body', ''))
    else:
        body = result.get('body', '')

    message = OutreachMessage.objects.create(
        campaign=campaign,
        lead=lead,
        subject=result.get('subject', ''),
        body=body,
        personalization_data={
            'key_hooks': result.get('key_hooks', []),
            'company_name': lead.company.name,
            'product_categories': lead.company.product_categories,
            'export_markets': lead.company.export_markets,
            'pain_points': lead.pain_points,
        },
        ai_model_used=campaign.ai_model_used,
        generation_prompt=campaign.system_prompt or '',
    )

    logger.info(f'Outreach message {message.id} generated for lead {lead_id}')
    return {
        'message_id': str(message.id),
        'lead_id': lead_id,
        'campaign_id': campaign_id,
        'status': 'completed',
    }
