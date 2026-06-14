import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


class TestDashboardViews:
    """Tests for the dashboard server-rendered views."""

    @pytest.fixture
    def dashboard_client(self, client, user):
        """Return a Django test client logged in as staff."""
        client.force_login(user)
        return client

    def test_index_requires_login(self, client):
        response = client.get(reverse('dashboard-index'))
        assert response.status_code == 302

    def test_index_as_staff(self, dashboard_client):
        response = dashboard_client.get(reverse('dashboard-index'))
        assert response.status_code == 200
        assert 'Total Companies' in response.content.decode('utf-8')

    def test_leads_page(self, dashboard_client, lead):
        response = dashboard_client.get(reverse('dashboard-leads'))
        assert response.status_code == 200
        assert lead.company.name in response.content.decode('utf-8')

    def test_leads_page_with_filter(self, dashboard_client, lead, lead2):
        response = dashboard_client.get(f"{reverse('dashboard-leads')}?status=NEW")
        assert response.status_code == 200

    def test_companies_page(self, dashboard_client, company):
        response = dashboard_client.get(reverse('dashboard-companies'))
        assert response.status_code == 200
        assert company.name in response.content.decode('utf-8')

    def test_companies_page_search(self, dashboard_client, company):
        response = dashboard_client.get(f"{reverse('dashboard-companies')}?search=Jaipur+Craft")
        assert response.status_code == 200
        assert company.name in response.content.decode('utf-8')

    def test_outreach_page(self, dashboard_client, campaign):
        response = dashboard_client.get(reverse('dashboard-outreach'))
        assert response.status_code == 200
        assert campaign.name in response.content.decode('utf-8')

    def test_outreach_page_with_campaign(self, dashboard_client, campaign, message):
        response = dashboard_client.get(f"{reverse('dashboard-outreach')}?campaign={campaign.id}")
        assert response.status_code == 200
        assert campaign.name in response.content.decode('utf-8')
