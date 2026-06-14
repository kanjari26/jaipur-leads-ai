import pytest
from apps.leads.models import Lead
from apps.companies.models import Company

pytestmark = pytest.mark.django_db


class TestLeadModel:
    """Tests for the Lead model."""

    def test_create_lead(self, lead, company):
        assert lead.company == company
        assert lead.status == Lead.Status.NEW
        assert lead.score == 65
        assert lead.priority == Lead.Priority.MEDIUM
        assert str(lead) == f'Lead: {company.name} ({lead.status})'

    def test_lead_score_auto_priority_high(self, company):
        lead = Lead.objects.create(company=company, score=85)
        assert lead.priority == Lead.Priority.HIGH

    def test_lead_score_auto_priority_medium(self, company):
        lead = Lead.objects.create(company=company, score=50)
        assert lead.priority == Lead.Priority.MEDIUM

    def test_lead_score_auto_priority_low(self, company):
        lead = Lead.objects.create(company=company, score=30)
        assert lead.priority == Lead.Priority.LOW

    def test_lead_default_status(self, company):
        lead = Lead.objects.create(company=company)
        assert lead.status == Lead.Status.NEW

    def test_one_to_one_company(self, lead, company):
        with pytest.raises(Exception):
            Lead.objects.create(company=company)

    def test_lead_ordering(self, lead, company2):
        lead2 = Lead.objects.create(company=company2, score=80)
        qs = Lead.objects.all()
        assert qs[0] == lead2  # higher score first


class TestLeadAPI:
    """Tests for the Lead API endpoints."""

    LIST_URL = '/api/v1/leads/'

    def test_list_leads_authenticated(self, api_client, lead):
        response = api_client.get(self.LIST_URL)
        assert response.status_code == 200
        assert response.data['count'] >= 1

    def test_list_leads_unauthenticated(self, unauth_client):
        response = unauth_client.get(self.LIST_URL)
        assert response.status_code == 401

    def test_retrieve_lead(self, api_client, lead):
        url = f'{self.LIST_URL}{lead.id}/'
        response = api_client.get(url)
        assert response.status_code == 200
        assert response.data['company']['name'] == lead.company.name

    def test_update_lead_status(self, api_client, lead):
        url = f'{self.LIST_URL}{lead.id}/'
        response = api_client.patch(url, {'status': 'CONTACTED'}, format='json')
        assert response.status_code == 200
        assert response.data['status'] == 'CONTACTED'

    def test_filter_by_status(self, api_client, lead, lead2):
        response = api_client.get(f'{self.LIST_URL}?status=NEW')
        assert response.status_code == 200
        for l in response.data['results']:
            assert l['status'] == 'NEW'

    def test_filter_by_score_range(self, api_client, lead, lead2):
        response = api_client.get(f'{self.LIST_URL}?score__gte=50')
        assert response.status_code == 200

    def test_analyze_endpoint(self, api_client, lead):
        url = f'{self.LIST_URL}{lead.id}/analyze/'
        response = api_client.post(url)
        assert response.status_code == 202
        assert 'task_id' in response.data

    def test_bulk_analyze(self, api_client, lead, lead2):
        url = f'{self.LIST_URL}bulk-analyze/'
        response = api_client.post(url, {'lead_ids': [str(lead.id), str(lead2.id)]}, format='json')
        assert response.status_code == 202
        assert response.data['lead_count'] == 2

    def test_bulk_analyze_no_ids(self, api_client):
        response = api_client.post(f'{self.LIST_URL}bulk-analyze/', {}, format='json')
        assert response.status_code == 400

    def test_stats_endpoint(self, api_client, lead, lead2):
        response = api_client.get(f'{self.LIST_URL}stats/')
        assert response.status_code == 200
        assert 'total_leads' in response.data
        assert 'by_status' in response.data
        assert 'average_score' in response.data

    def test_export_csv(self, api_client, lead):
        response = api_client.get(f'{self.LIST_URL}export/')
        assert response.status_code == 200
        assert response['Content-Type'] == 'text/csv'
