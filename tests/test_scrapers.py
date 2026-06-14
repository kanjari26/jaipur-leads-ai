from unittest.mock import patch, Mock
import pytest
from apps.scraper.scrapers.base import BaseScraper
from apps.scraper.scrapers.indiamart import IndiaMartScraper
from apps.scraper.scrapers.justdial import JustDialScraper
from apps.scraper.scrapers.website_scraper import WebsiteScraper

pytestmark = pytest.mark.django_db


class TestBaseScraper:
    """Tests for the BaseScraper abstract class."""

    def test_get_headers_contains_user_agent(self):
        scraper = IndiaMartScraper()
        headers = scraper.get_headers()
        assert 'User-Agent' in headers
        assert 'Accept' in headers

    def test_parse_company_returns_dict(self):
        scraper = IndiaMartScraper()
        raw = {
            'name': 'Test Co',
            'website': 'https://test.com',
            'source': 'indiamart',
        }
        result = scraper.parse_company(raw)
        assert result['name'] == 'Test Co'
        assert result['city'] == 'Jaipur'
        assert result['source'] == 'indiamart'


class TestScraperAPI:
    """Tests for the Scraper API endpoints."""

    RUN_URL = '/api/v1/scraper/run/'
    JOBS_URL = '/api/v1/scraper/jobs/'

    def test_run_scraper_auth_required(self, unauth_client):
        response = unauth_client.post(self.RUN_URL, {'source': 'indiamart', 'queries': ['test']}, format='json')
        assert response.status_code == 401

    def test_run_scraper_validation(self, api_client):
        response = api_client.post(self.RUN_URL, {}, format='json')
        assert response.status_code == 400

    def test_run_scraper_invalid_source(self, api_client):
        response = api_client.post(self.RUN_URL, {'source': 'invalid', 'queries': ['test']}, format='json')
        assert response.status_code == 400

    def test_run_scraper_empty_queries(self, api_client):
        response = api_client.post(self.RUN_URL, {'source': 'indiamart', 'queries': []}, format='json')
        assert response.status_code == 400

    def test_job_list(self, api_client):
        response = api_client.get(self.JOBS_URL)
        assert response.status_code == 200

    def test_job_status_invalid_id(self, api_client):
        response = api_client.get(f'{self.JOBS_URL}invalid-task-id/')
        assert response.status_code == 404

    @patch('apps.scraper.views.scrape_directory_task.delay')
    def test_run_scraper_triggers_task(self, mock_delay, api_client):
        mock_task = Mock()
        mock_task.id = 'test-task-id'
        mock_delay.return_value = mock_task

        response = api_client.post(
            self.RUN_URL,
            {'source': 'indiamart', 'queries': ['handicraft jaipur']},
            format='json',
        )
        assert response.status_code == 202
        assert response.data['task_id'] == 'test-task-id'
        mock_delay.assert_called_once_with('indiamart', ['handicraft jaipur'])
