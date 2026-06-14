import pytest
from django.db import IntegrityError
from apps.companies.models import Company, Contact

pytestmark = pytest.mark.django_db


class TestCompanyModel:
    """Tests for the Company model."""

    def test_create_company(self, company):
        assert company.name == 'Jaipur Craft Exports'
        assert company.website == 'https://jaipurcraftexports.com'
        assert company.city == 'Jaipur'
        assert company.state == 'Rajasthan'
        assert company.country == 'India'
        assert 'blue pottery' in company.product_categories
        assert company.source == 'indiamart'
        assert company.is_verified is False
        assert str(company) == 'Jaipur Craft Exports'

    def test_unique_website(self, company):
        with pytest.raises(IntegrityError):
            Company.objects.create(
                name='Duplicate',
                website=company.website,
                source='test',
            )

    def test_default_values(self):
        c = Company.objects.create(name='Test Co', source='test')
        assert c.city == 'Jaipur'
        assert c.state == 'Rajasthan'
        assert c.country == 'India'
        assert c.product_categories == []
        assert c.raw_data == {}

    def test_company_ordering(self, company, company2):
        qs = Company.objects.all()
        assert qs[0] == company2  # newest first (auto_now_add)
        assert qs[1] == company

    def test_contact_relation(self, company):
        contact = Contact.objects.create(
            company=company,
            name='Ramesh Kumar',
            designation='CEO',
            email='ramesh@example.com',
            is_primary=True,
        )
        assert contact.company == company
        assert str(contact) == f'Ramesh Kumar @ {company.name}'
        assert company.contacts.count() == 1


class TestCompanyAPI:
    """Tests for the Company API endpoints."""

    LIST_URL = '/api/v1/companies/'

    def test_list_companies_authenticated(self, api_client, company, company2):
        response = api_client.get(self.LIST_URL)
        assert response.status_code == 200
        assert response.data['count'] >= 2

    def test_list_companies_unauthenticated(self, unauth_client):
        response = unauth_client.get(self.LIST_URL)
        assert response.status_code == 401

    def test_create_company(self, api_client):
        data = {
            'name': 'New Handicraft Co',
            'website': 'https://newhandicraft.in',
            'email': 'info@newhandicraft.in',
            'phone': '+919876543210',
            'product_categories': ['handicrafts', 'jewelry'],
            'source': 'manual',
        }
        response = api_client.post(self.LIST_URL, data, format='json')
        assert response.status_code == 201
        assert response.data['name'] == 'New Handicraft Co'

    def test_create_company_validation(self, api_client):
        response = api_client.post(self.LIST_URL, {}, format='json')
        assert response.status_code == 400

    def test_retrieve_company(self, api_client, company):
        url = f'{self.LIST_URL}{company.id}/'
        response = api_client.get(url)
        assert response.status_code == 200
        assert response.data['name'] == company.name

    def test_update_company(self, api_client, company):
        url = f'{self.LIST_URL}{company.id}/'
        response = api_client.patch(url, {'is_verified': True}, format='json')
        assert response.status_code == 200
        assert response.data['is_verified'] is True

    def test_delete_company(self, api_client, company):
        url = f'{self.LIST_URL}{company.id}/'
        response = api_client.delete(url)
        assert response.status_code == 204
        assert Company.objects.filter(id=company.id).exists() is False

    def test_filter_by_source(self, api_client, company, company2):
        response = api_client.get(f'{self.LIST_URL}?source=justdial')
        assert response.status_code == 200
        assert all(c['source'] == 'justdial' for c in response.data['results'])

    def test_filter_by_city(self, api_client, company):
        response = api_client.get(f'{self.LIST_URL}?city=Jaipur')
        assert response.status_code == 200

    def test_search(self, api_client, company):
        response = api_client.get(f'{self.LIST_URL}?search=Blue+Pottery')
        assert response.status_code == 200

    def test_enrich_endpoint(self, api_client, company):
        url = f'{self.LIST_URL}{company.id}/enrich/'
        response = api_client.post(url)
        assert response.status_code == 202
        assert 'task_id' in response.data

    def test_enrich_no_website(self, api_client):
        c = Company.objects.create(name='No Web Co', source='test')
        url = f'{self.LIST_URL}{c.id}/enrich/'
        response = api_client.post(url)
        assert response.status_code == 400

    def test_export_csv(self, api_client, company):
        response = api_client.get(f'{self.LIST_URL}export/')
        assert response.status_code == 200
        assert response['Content-Type'] == 'text/csv'
        assert 'ID' in response.content.decode('utf-8')
