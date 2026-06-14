import logging
from typing import Optional

from django.conf import settings

from apps.companies.models import Company

logger = logging.getLogger('ai_engine')

HANDICRAFT_PAIN_POINTS = {
    'digital_presence': {
        'keywords': ['no website', 'no online', 'offline', 'no digital'],
        'pain': 'Limited or no digital presence for international visibility',
        'severity': 'HIGH',
    },
    'export_inefficiency': {
        'keywords': ['export', 'international', 'shipping', 'logistics'],
        'pain': 'Manual export documentation and logistics management',
        'severity': 'MEDIUM',
    },
    'catalog_management': {
        'keywords': ['catalog', 'product list', 'inventory', 'stock'],
        'pain': 'Manual product catalog updates and inventory tracking',
        'severity': 'MEDIUM',
    },
    'buyer_outreach': {
        'keywords': ['buyer', 'client', 'customer', 'lead', 'enquiry'],
        'pain': 'Inefficient manual buyer outreach and follow-up process',
        'severity': 'HIGH',
    },
    'order_tracking': {
        'keywords': ['order', 'tracking', 'status', 'production'],
        'pain': 'Lack of real-time order tracking and production monitoring',
        'severity': 'MEDIUM',
    },
    'quality_control': {
        'keywords': ['quality', 'inspection', 'qc', 'defect'],
        'pain': 'Manual quality control processes with delayed feedback',
        'severity': 'LOW',
    },
    'pricing': {
        'keywords': ['pricing', 'quotation', 'quote', 'estimate'],
        'pain': 'Time-consuming manual quotation and pricing process',
        'severity': 'MEDIUM',
    },
    'communication': {
        'keywords': ['language', 'communication', 'translation', 'barrier'],
        'pain': 'Language and communication barriers with international buyers',
        'severity': 'MEDIUM',
    },
}


class PainPointDetector:
    """Analyzes company data to detect likely business pain points."""

    def detect(self, company: Company) -> list[dict]:
        """Detect pain points by analyzing company description and metadata."""
        detected = []
        text_to_analyze = ' '.join(filter(None, [
            company.description or '',
            company.name or '',
            ' '.join(company.product_categories or []),
        ])).lower()

        for key, config in HANDICRAFT_PAIN_POINTS.items():
            if any(kw in text_to_analyze for kw in config['keywords']):
                detected.append({
                    'id': key,
                    'pain_point': config['pain'],
                    'severity': config['severity'],
                })

        if not detected:
            detected.append({
                'id': 'general_digital_adoption',
                'pain_point': (
                    'Slow adoption of digital tools for business operations '
                    'and customer acquisition'
                ),
                'severity': 'MEDIUM',
            })

        return detected

    def analyze_text(self, text: str) -> list[dict]:
        """Analyze arbitrary text for pain point keywords."""
        detected = []
        text_lower = text.lower()
        for key, config in HANDICRAFT_PAIN_POINTS.items():
            if any(kw in text_lower for kw in config['keywords']):
                detected.append({
                    'id': key,
                    'pain_point': config['pain'],
                    'severity': config['severity'],
                })
        return detected
