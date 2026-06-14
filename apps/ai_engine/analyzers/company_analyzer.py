import json
import logging
from typing import Optional

from django.conf import settings

from apps.companies.models import Company

logger = logging.getLogger('ai_engine')


class CompanyAnalyzer:
    """Analyzes company data using AI to generate lead scores, pain points, and opportunities."""

    def __init__(self):
        self.openai_client = None
        self.gemini_model = None
        self._init_clients()

    def _init_clients(self) -> None:
        """Initialize AI clients based on available API keys."""
        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.warning(f'Failed to init OpenAI client: {e}')
        if settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.gemini_model = genai.GenerativeModel('gemini-1.5-pro')
            except Exception as e:
                logger.warning(f'Failed to init Gemini client: {e}')

    def analyze(self, company: Company) -> dict:
        """Run AI analysis on a company. Tries OpenAI first, then Gemini, then fallback."""
        result = self._analyze_with_openai(company)
        if result is None:
            result = self._analyze_with_gemini(company)
        if result is None:
            result = self._fallback_analysis(company)
        return result

    def _analyze_with_openai(self, company: Company) -> Optional[dict]:
        """Analyze using OpenAI GPT-4o with structured JSON output."""
        if not self.openai_client:
            return None
        try:
            prompt = self._build_prompt(company)
            response = self.openai_client.chat.completions.create(
                model='gpt-4o',
                messages=[
                    {
                        'role': 'system',
                        'content': (
                            'You are a B2B sales analyst specializing in AI automation '
                            'for Indian handicraft exporters. Return valid JSON only.'
                        ),
                    },
                    {'role': 'user', 'content': prompt},
                ],
                response_format={'type': 'json_object'},
                temperature=0.3,
                max_tokens=1500,
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error(f'OpenAI analysis error: {e}')
            return None

    def _analyze_with_gemini(self, company: Company) -> Optional[dict]:
        """Analyze using Gemini 1.5 Pro as fallback."""
        if not self.gemini_model:
            return None
        try:
            prompt = self._build_prompt(company)
            system = (
                'You are a B2B sales analyst specializing in AI automation '
                'for Indian handicraft exporters. Return valid JSON only, no markdown.'
            )
            response = self.gemini_model.generate_content(
                f'{system}\n\n{prompt}',
                generation_config={
                    'temperature': 0.3,
                    'max_output_tokens': 1500,
                },
            )
            text = response.text.strip()
            if text.startswith('```json'):
                text = text[7:]
            if text.startswith('```'):
                text = text[3:]
            if text.endswith('```'):
                text = text[:-3]
            return json.loads(text.strip())
        except Exception as e:
            logger.error(f'Gemini analysis error: {e}')
            return None

    def _build_prompt(self, company: Company) -> str:
        """Build the analysis prompt from company data."""
        categories = ', '.join(company.product_categories or ['general handicrafts'])
        markets = ', '.join(company.export_markets or ['domestic'])
        certs = ', '.join(company.certifications or ['none listed'])
        return f"""
Analyze this handicraft business for B2B lead qualification:

Company: {company.name}
Website: {company.website or 'N/A'}
Description: {company.description or 'N/A'}
Product Categories: {categories}
Export Markets: {markets}
Certifications: {certs}
Founded: {company.founded_year or 'N/A'}
Employees: {company.employee_count_range or 'N/A'}
Turnover: {company.annual_turnover_range or 'N/A'}
Source: {company.source}

Return JSON with:
- lead_score (0-100)
- score_reason (string explaining the score)
- pain_points (list of likely business pain points related to digital/AI adoption)
- ai_opportunities (list of objects with title, description, estimated_impact HIGH/MEDIUM/LOW, implementation_complexity HIGH/MEDIUM/LOW)
- recommended_approach (string)
- best_contact_time (string like "morning", "afternoon", "evening")
"""

    def _fallback_analysis(self, company: Company) -> dict:
        """Return a rule-based analysis when AI APIs are unavailable."""
        has_website = bool(company.website)
        has_email = bool(company.email)
        has_export = bool(company.export_markets)

        score = 50
        reasons = []
        if has_website:
            score += 15
            reasons.append('Has an online presence')
        if has_email:
            score += 10
            reasons.append('Has public contact email')
        if has_export:
            score += 15
            reasons.append('Already exports internationally')
        if not has_website:
            score -= 10
            reasons.append('No website found - needs digital presence')

        score = max(0, min(100, score))
        pain_points = [
            'Limited online visibility for international buyers',
            'Manual order management and inventory tracking',
            'Lack of digital catalog for product showcase',
        ]
        if not has_website:
            pain_points.insert(0, 'No company website or online presence')

        return {
            'lead_score': score,
            'score_reason': '; '.join(reasons),
            'pain_points': pain_points,
            'ai_opportunities': [
                {
                    'title': 'AI-Powered Product Catalog',
                    'description': (
                        'Create an AI-generated digital catalog with automated '
                        'product descriptions and SEO optimization'
                    ),
                    'estimated_impact': 'HIGH',
                    'implementation_complexity': 'LOW',
                },
                {
                    'title': 'Automated Buyer Outreach',
                    'description': (
                        'Use AI to generate personalized email campaigns for '
                        'international buyers based on product categories'
                    ),
                    'estimated_impact': 'HIGH',
                    'implementation_complexity': 'MEDIUM',
                },
            ],
            'recommended_approach': (
                'Start with building a digital catalog, then proceed to automated outreach.'
            ),
            'best_contact_time': 'morning',
        }
