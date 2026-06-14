import uuid
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.companies.models import Company
from apps.leads.models import Lead
from apps.outreach.models import OutreachCampaign, OutreachMessage

User = get_user_model()


@pytest.fixture
def user() -> User:
    """Create a staff user for testing."""
    return User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123',
        is_staff=True,
    )


@pytest.fixture
def api_client(user) -> APIClient:
    """Return an API client authenticated with JWT."""
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    return client


@pytest.fixture
def unauth_client() -> APIClient:
    """Return an unauthenticated API client."""
    return APIClient()


@pytest.fixture
def company() -> Company:
    """Create a sample handicraft company."""
    return Company.objects.create(
        name='Jaipur Craft Exports',
        website='https://jaipurcraftexports.com',
        email='info@jaipurcraftexports.com',
        phone='+919999988888',
        address='12, Industrial Area, Vishwakarma Marg',
        city='Jaipur',
        state='Rajasthan',
        country='India',
        pincode='302013',
        product_categories=['blue pottery', 'handicrafts', 'home decor'],
        description='Leading exporter of blue pottery and handicrafts from Jaipur.',
        export_markets=['USA', 'UK', 'Europe'],
        certifications=['ISO 9001'],
        source='indiamart',
        is_verified=False,
    )


@pytest.fixture
def company2() -> Company:
    """Create a second sample company."""
    return Company.objects.create(
        name='Block Print House',
        website='https://blockprinthouse.in',
        email='info@blockprinthouse.in',
        product_categories=['block print', 'textiles', 'handicrafts'],
        export_markets=['Germany', 'France'],
        source='justdial',
        city='Jaipur',
    )


@pytest.fixture
def lead(company) -> Lead:
    """Create a lead associated with the sample company."""
    return Lead.objects.create(
        company=company,
        status=Lead.Status.NEW,
        score=65,
        score_reason='Has website and exports to multiple markets',
        pain_points=['Limited online visibility', 'Manual order management'],
        priority=Lead.Priority.HIGH,
    )


@pytest.fixture
def lead2(company2) -> Lead:
    """Create a second lead."""
    return Lead.objects.create(
        company=company2,
        status=Lead.Status.ENRICHED,
        score=45,
        priority=Lead.Priority.MEDIUM,
    )


@pytest.fixture
def campaign(user) -> OutreachCampaign:
    """Create a sample outreach campaign."""
    return OutreachCampaign.objects.create(
        name='Q4 Handicraft Outreach',
        description='Campaign targeting handicraft exporters for Q4',
        campaign_type=OutreachCampaign.CampaignType.EMAIL,
        status=OutreachCampaign.Status.DRAFT,
        target_product_categories=['handicrafts', 'blue pottery'],
        target_export_markets=['USA', 'Europe'],
        ai_model_used='gpt-4o',
        system_prompt='You are a B2B sales copywriter...',
        created_by=user,
    )


@pytest.fixture
def message(lead, campaign) -> OutreachMessage:
    """Create a sample outreach message."""
    return OutreachMessage.objects.create(
        campaign=campaign,
        lead=lead,
        subject='Scaling your handicraft exports with AI',
        body='Dear Jaipur Craft Exports, we noticed your amazing blue pottery...',
        personalization_data={
            'key_hooks': ['referenced product category', 'mentioned export markets'],
            'company_name': 'Jaipur Craft Exports',
        },
        status=OutreachMessage.Status.DRAFT,
    )
