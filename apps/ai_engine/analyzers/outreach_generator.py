import json
import logging
from typing import Optional

from django.conf import settings

from apps.leads.models import Lead
from apps.outreach.models import OutreachCampaign

logger = logging.getLogger('ai_engine')


class OutreachGenerator:
    """Generates personalized AI outreach messages for leads."""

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

    def generate(self, lead: Lead, campaign: OutreachCampaign) -> dict:
        """Generate outreach content. Tries OpenAI first, then Gemini, then fallback."""
        result = self._generate_with_openai(lead, campaign)
        if result is None:
            result = self._generate_with_gemini(lead, campaign)
        if result is None:
            result = self._fallback_outreach(lead)
        return result

    def _generate_with_openai(self, lead: Lead, campaign: OutreachCampaign) -> Optional[dict]:
        """Generate outreach using OpenAI GPT-4o."""
        if not self.openai_client:
            return None
        try:
            prompt = self._build_prompt(lead, campaign)
            system = campaign.system_prompt or self._default_system_prompt()
            response = self.openai_client.chat.completions.create(
                model='gpt-4o',
                messages=[
                    {'role': 'system', 'content': system},
                    {'role': 'user', 'content': prompt},
                ],
                response_format={'type': 'json_object'},
                temperature=0.7,
                max_tokens=1000,
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error(f'OpenAI outreach generation error: {e}')
            return None

    def _generate_with_gemini(self, lead: Lead, campaign: OutreachCampaign) -> Optional[dict]:
        """Generate outreach using Gemini 1.5 Pro."""
        if not self.gemini_model:
            return None
        try:
            prompt = self._build_prompt(lead, campaign)
            system = campaign.system_prompt or self._default_system_prompt()
            response = self.gemini_model.generate_content(
                f'{system}\n\n{prompt}',
                generation_config={
                    'temperature': 0.7,
                    'max_output_tokens': 1000,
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
            logger.error(f'Gemini outreach generation error: {e}')
            return None

    def _build_prompt(self, lead: Lead, campaign: OutreachCampaign) -> str:
        """Build the outreach generation prompt from lead and campaign data."""
        company = lead.company
        categories = ', '.join(company.product_categories or ['handicrafts'])
        markets = ', '.join(company.export_markets or ['domestic market'])
        pain_points_text = ', '.join(lead.pain_points or ['business growth'])

        return f"""
Write a personalized outreach message for this handicraft business:

Company: {company.name}
Product Categories: {categories}
Export Markets: {markets}
Pain Points: {pain_points_text}
Campaign Type: {campaign.campaign_type}

Return JSON with:
- subject (email subject line, max 10 words)
- body (personalized email body under 200 words)
- whatsapp_message (shorter WhatsApp version under 100 words)
- key_hooks (list of personalization hooks used)

Rules:
- Open with a specific observation about their business
- Reference their product category and export markets
- Propose ONE specific AI automation use case relevant to their business
- Include a clear, low-friction CTA
- Sound human, not like a sales template
- Be under 200 words for email, 100 for WhatsApp
"""

    def _default_system_prompt(self) -> str:
        return (
            'You are a B2B sales copywriter for an AI automation agency targeting '
            'Indian handicraft exporters. Write personalized, human-sounding outreach '
            'messages. Return valid JSON only.'
        )

    def _fallback_outreach(self, lead: Lead) -> dict:
        """Generate a basic template-based outreach when AI APIs are unavailable."""
        company = lead.company
        categories = ', '.join(company.product_categories or ['quality handicrafts'])
        return {
            'subject': f'Scaling {company.name}\'s handicraft exports with AI',
            'body': (
                f"Hi there,\n\n"
                f"I noticed {company.name}'s work in {categories} - "
                f"impressive craftsmanship that deserves wider international visibility.\n\n"
                f"Many Jaipur handicraft businesses like yours struggle with "
                f"manual order management and limited digital catalog reach. "
                f"We help handicraft exporters automate their buyer outreach "
                f"and create AI-powered product catalogs that attract international buyers.\n\n"
                f"Would you be open to a 15-minute call to explore how this could work for "
                f"{company.name}?\n\n"
                f"Best regards,\nAI Automation Team"
            ),
            'whatsapp_message': (
                f"Hi! Noticed {company.name}'s work in {categories}. "
                f"We help Jaipur handicraft exporters automate buyer outreach "
                f"with AI. Free 15-min consultation - interested?"
            ),
            'key_hooks': [
                'referenced their product category',
                'mentioned Jaipur/handicraft context',
            ],
        }
