import pytest
from unittest.mock import patch, MagicMock
from apps.ai_engine.analyzers.company_analyzer import CompanyAnalyzer
from apps.ai_engine.analyzers.pain_point_detector import PainPointDetector
from apps.ai_engine.analyzers.outreach_generator import OutreachGenerator
from apps.ai_engine.tasks import analyze_lead_task, generate_outreach_task

pytestmark = pytest.mark.django_db


class TestCompanyAnalyzer:
    """Tests for the CompanyAnalyzer."""

    def test_fallback_analysis(self, company):
        analyzer = CompanyAnalyzer()
        result = analyzer._fallback_analysis(company)
        assert 'lead_score' in result
        assert 0 <= result['lead_score'] <= 100
        assert 'pain_points' in result
        assert len(result['pain_points']) > 0
        assert 'ai_opportunities' in result

    def test_fallback_analysis_no_website(self):
        from apps.companies.models import Company
        c = Company.objects.create(name='No Web Co', source='test')
        analyzer = CompanyAnalyzer()
        result = analyzer._fallback_analysis(c)
        assert result['lead_score'] <= 50

    def test_fallback_analysis_with_website_and_export(self, company):
        analyzer = CompanyAnalyzer()
        result = analyzer._fallback_analysis(company)
        assert result['lead_score'] >= 60

    def test_build_prompt_includes_company_data(self, company):
        analyzer = CompanyAnalyzer()
        prompt = analyzer._build_prompt(company)
        assert company.name in prompt
        assert 'blue pottery' in prompt or 'handicrafts' in prompt
        assert 'USA' in prompt

    @patch('apps.ai_engine.analyzers.company_analyzer.CompanyAnalyzer._analyze_with_openai')
    def test_analyze_tries_openai_first(self, mock_openai, company):
        mock_openai.return_value = {'lead_score': 85, 'score_reason': 'test'}
        analyzer = CompanyAnalyzer()
        result = analyzer.analyze(company)
        mock_openai.assert_called_once_with(company)
        assert result['lead_score'] == 85

    @patch('apps.ai_engine.analyzers.company_analyzer.CompanyAnalyzer._analyze_with_openai')
    @patch('apps.ai_engine.analyzers.company_analyzer.CompanyAnalyzer._analyze_with_gemini')
    def test_analyze_falls_back_to_gemini(self, mock_gemini, mock_openai, company):
        mock_openai.return_value = None
        mock_gemini.return_value = {'lead_score': 72, 'score_reason': 'gemini test'}
        analyzer = CompanyAnalyzer()
        result = analyzer.analyze(company)
        mock_gemini.assert_called_once_with(company)
        assert result['lead_score'] == 72

    @patch('apps.ai_engine.analyzers.company_analyzer.CompanyAnalyzer._analyze_with_openai')
    @patch('apps.ai_engine.analyzers.company_analyzer.CompanyAnalyzer._analyze_with_gemini')
    def test_analyze_falls_back_to_rule_based(self, mock_gemini, mock_openai, company):
        mock_openai.return_value = None
        mock_gemini.return_value = None
        analyzer = CompanyAnalyzer()
        result = analyzer.analyze(company)
        assert 'lead_score' in result
        assert result['lead_score'] >= 0


class TestPainPointDetector:
    """Tests for the PainPointDetector."""

    def test_detect_with_keywords(self, company):
        detector = PainPointDetector()
        points = detector.detect(company)
        assert len(points) > 0
        assert all('pain_point' in p for p in points)

    def test_detect_general_fallback(self):
        from apps.companies.models import Company
        c = Company.objects.create(name='Simple Co', source='test')
        detector = PainPointDetector()
        points = detector.detect(c)
        assert len(points) >= 1

    def test_analyze_text(self):
        detector = PainPointDetector()
        points = detector.analyze_text('We need help with export logistics and quality control')
        assert len(points) >= 1
        types = [p['id'] for p in points]
        assert 'export_inefficiency' in types or 'quality_control' in types


class TestOutreachGenerator:
    """Tests for the OutreachGenerator."""

    def test_fallback_outreach(self, lead):
        generator = OutreachGenerator()
        result = generator._fallback_outreach(lead)
        assert 'subject' in result
        assert 'body' in result
        assert 'whatsapp_message' in result
        assert 'key_hooks' in result
        assert lead.company.name in result['body']

    def test_build_prompt_includes_lead_info(self, lead, campaign):
        generator = OutreachGenerator()
        prompt = generator._build_prompt(lead, campaign)
        assert lead.company.name in prompt
        assert campaign.campaign_type in prompt


class TestAITasks:
    """Tests for the AI Celery tasks."""

    def test_analyze_lead_task_not_found(self):
        result = analyze_lead_task('00000000-0000-0000-0000-000000000001')
        assert result['status'] == 'error'
        assert result['error'] == 'not_found'

    def test_analyze_lead_task_success(self, lead):
        result = analyze_lead_task(str(lead.id))
        assert result['status'] == 'completed'
        assert 'score' in result

    def test_generate_outreach_task_not_found(self):
        result = generate_outreach_task(
            '00000000-0000-0000-0000-000000000001',
            '00000000-0000-0000-0000-000000000002',
        )
        assert result['status'] == 'error'

    def test_generate_outreach_task_success(self, lead, campaign):
        result = generate_outreach_task(str(lead.id), str(campaign.id))
        assert result['status'] == 'completed'
        assert 'message_id' in result
