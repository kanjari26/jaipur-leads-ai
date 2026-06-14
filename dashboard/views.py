import logging
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Avg, Q
from apps.companies.models import Company
from apps.leads.models import Lead
from apps.outreach.models import OutreachCampaign, OutreachMessage

logger = logging.getLogger(__name__)


@staff_member_required
def dashboard_index(request):
    """Dashboard home with KPI cards, charts, and recent activity."""
    total_companies = Company.objects.count()
    total_leads = Lead.objects.count()
    verified_companies = Company.objects.filter(is_verified=True).count()

    score_stats = Lead.objects.filter(score__isnull=False).aggregate(
        avg_score=Avg('score'),
        max_score=Avg('score'),
    )
    avg_lead_score = round(score_stats['avg_score'] or 0, 1)

    leads_by_status = (
        Lead.objects.values('status')
        .annotate(count=Count('id'))
        .order_by('status')
    )
    status_labels = [item['status'] for item in leads_by_status]
    status_counts = [item['count'] for item in leads_by_status]

    top_leads = (
        Lead.objects.select_related('company')
        .filter(score__isnull=False)
        .order_by('-score')[:5]
    )
    recent_companies = Company.objects.order_by('-created_at')[:10]

    context = {
        'total_companies': total_companies,
        'total_leads': total_leads,
        'verified_companies': verified_companies,
        'avg_lead_score': avg_lead_score,
        'status_labels': status_labels,
        'status_counts': status_counts,
        'top_leads': top_leads,
        'recent_companies': recent_companies,
    }
    return render(request, 'dashboard/index.html', context)


@staff_member_required
def dashboard_leads(request):
    """Leads management page with filtering and detail modals."""
    leads = (
        Lead.objects.select_related('company', 'assigned_to')
        .prefetch_related('outreach_messages__campaign')
        .all()
    )

    status_filter = request.GET.get('status')
    priority_filter = request.GET.get('priority')
    if status_filter:
        leads = leads.filter(status=status_filter)
    if priority_filter:
        leads = leads.filter(priority=priority_filter)

    leads = leads.order_by('-score', '-created_at')

    context = {
        'leads': leads,
        'status_choices': Lead.Status.choices,
        'priority_choices': Lead.Priority.choices,
        'current_status': status_filter,
        'current_priority': priority_filter,
    }
    return render(request, 'dashboard/leads.html', context)


@staff_member_required
def dashboard_companies(request):
    """Companies list page with search."""
    companies = Company.objects.select_related('lead').all()

    search = request.GET.get('search')
    if search:
        companies = companies.filter(name__icontains=search)

    source_filter = request.GET.get('source')
    if source_filter:
        companies = companies.filter(source=source_filter)

    companies = companies.order_by('-created_at')

    context = {
        'companies': companies,
        'sources': Company.objects.values_list('source', flat=True).distinct(),
        'current_search': search,
        'current_source': source_filter,
    }
    return render(request, 'dashboard/companies.html', context)


@staff_member_required
def dashboard_outreach(request):
    """Outreach campaigns page with generated messages."""
    campaigns = OutreachCampaign.objects.annotate(
        msg_count=Count('messages'),
        sent_count=Count('messages', filter=Q(messages__status='SENT')),
    ).order_by('-created_at')

    campaign_id = request.GET.get('campaign')
    selected_campaign = None
    messages = []

    if campaign_id:
        try:
            selected_campaign = OutreachCampaign.objects.get(id=campaign_id)
            messages = (
                OutreachMessage.objects.filter(campaign=selected_campaign)
                .select_related('lead__company')
                .order_by('-created_at')
            )
        except OutreachCampaign.DoesNotExist:
            pass

    context = {
        'campaigns': campaigns,
        'selected_campaign': selected_campaign,
        'messages': messages,
    }
    return render(request, 'dashboard/outreach.html', context)
