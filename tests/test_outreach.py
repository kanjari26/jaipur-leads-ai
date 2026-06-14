import pytest
from django.utils import timezone
from apps.outreach.models import OutreachCampaign, OutreachMessage

pytestmark = pytest.mark.django_db


class TestOutreachCampaignModel:
    """Tests for the OutreachCampaign model."""

    def test_create_campaign(self, campaign, user):
        assert campaign.name == 'Q4 Handicraft Outreach'
        assert campaign.campaign_type == OutreachCampaign.CampaignType.EMAIL
        assert campaign.status == OutreachCampaign.Status.DRAFT
        assert campaign.created_by == user
        assert str(campaign) == 'Q4 Handicraft Outreach'

    def test_campaign_defaults(self, user):
        c = OutreachCampaign.objects.create(
            name='Test Campaign',
            created_by=user,
        )
        assert c.campaign_type == OutreachCampaign.CampaignType.EMAIL
        assert c.status == OutreachCampaign.Status.DRAFT
        assert c.ai_model_used == 'gpt-4o'


class TestOutreachMessageModel:
    """Tests for the OutreachMessage model."""

    def test_create_message(self, message, lead, campaign):
        assert message.lead == lead
        assert message.campaign == campaign
        assert message.status == OutreachMessage.Status.DRAFT
        assert str(message) == f'Msg to {lead.company.name} ({message.status})'

    def test_message_defaults(self, lead, campaign):
        m = OutreachMessage.objects.create(
            campaign=campaign,
            lead=lead,
            body='Test body',
        )
        assert m.status == OutreachMessage.Status.DRAFT
        assert m.personalization_data == {}
        assert m.ai_model_used == 'gpt-4o'


class TestOutreachAPI:
    """Tests for the Outreach API endpoints."""

    CAMPAIGN_URL = '/api/v1/outreach/campaigns/'
    MESSAGE_URL = '/api/v1/outreach/messages/'

    def test_list_campaigns(self, api_client, campaign):
        response = api_client.get(self.CAMPAIGN_URL)
        assert response.status_code == 200
        assert response.data['count'] >= 1

    def test_create_campaign(self, api_client, user):
        data = {
            'name': 'Winter Campaign',
            'campaign_type': 'EMAIL',
            'target_product_categories': ['handicrafts'],
        }
        response = api_client.post(self.CAMPAIGN_URL, data, format='json')
        assert response.status_code == 201
        assert response.data['name'] == 'Winter Campaign'

    def test_retrieve_campaign(self, api_client, campaign):
        url = f'{self.CAMPAIGN_URL}{campaign.id}/'
        response = api_client.get(url)
        assert response.status_code == 200
        assert response.data['name'] == campaign.name

    def test_generate_messages(self, api_client, campaign, lead):
        url = f'{self.CAMPAIGN_URL}{campaign.id}/generate/'
        response = api_client.post(url)
        assert response.status_code == 202
        assert 'group_task_id' in response.data

    def test_list_messages(self, api_client, message):
        response = api_client.get(self.MESSAGE_URL)
        assert response.status_code == 200
        assert response.data['count'] >= 1

    def test_retrieve_message(self, api_client, message):
        url = f'{self.MESSAGE_URL}{message.id}/'
        response = api_client.get(url)
        assert response.status_code == 200
        assert response.data['subject'] == message.subject

    def test_mark_sent(self, api_client, message):
        url = f'{self.MESSAGE_URL}{message.id}/mark-sent/'
        response = api_client.patch(url, format='json')
        assert response.status_code == 200
        assert response.data['status'] == 'SENT'

    def test_mark_sent_with_timestamp(self, api_client, message):
        url = f'{self.MESSAGE_URL}{message.id}/mark-sent/'
        now = timezone.now().isoformat()
        response = api_client.patch(url, {'sent_at': now}, format='json')
        assert response.status_code == 200
        assert response.data['status'] == 'SENT'

    def test_filter_messages_by_status(self, api_client, message):
        response = api_client.get(f'{self.MESSAGE_URL}?status=DRAFT')
        assert response.status_code == 200

    def test_stats_endpoint(self, api_client, message):
        response = api_client.get('/api/v1/outreach/stats/')
        assert response.status_code == 200
        assert 'total_campaigns' in response.data
        assert 'total_messages' in response.data
