import re
import logging

from bs4 import BeautifulSoup

from .base import BaseScraper
from core.utils import extract_emails, extract_phones

logger = logging.getLogger('scraper')


class JustDialScraper(BaseScraper):
    """Scraper for JustDial handicraft business listings in Jaipur."""

    SEARCH_URL = 'https://www.justdial.com/Jaipur/'

    def scrape(self, query: str) -> list[dict]:
        """Scrape JustDial search results for a given query in Jaipur."""
        results = []
        search_path = query.replace(' ', '-') + '/page-1'
        url = self.SEARCH_URL + search_path

        response = self.fetch(url)
        if response is None:
            logger.warning(f'No response for query: {query}')
            return results

        soup = BeautifulSoup(response.text, 'html.parser')
        listings = (
            soup.select('[class*="store"]')
            or soup.select('[class*="result"]')
            or soup.select('[class*="list"]')
            or soup.select('li[class*="cnt"]')
        )

        for item in listings:
            raw = self._extract_listing(item, query)
            if raw.get('name'):
                results.append(raw)

        logger.info(f'JustDial: scraped {len(results)} companies for query "{query}"')
        return results

    def _extract_listing(self, item, query: str) -> dict:
        """Extract raw data from a single JustDial listing element."""
        name_tag = (
            item.select_one('h2 a')
            or item.select_one('h2 span')
            or item.select_one('[class*="name"] a')
        )
        name = name_tag.get_text(strip=True) if name_tag else None

        website_tag = item.select_one('a[class*="website"]') or item.select_one('a[href*="http"]')
        website = website_tag.get('href') if website_tag and website_tag.get('href', '').startswith('http') else None

        address_tag = (
            item.select_one('[class*="address"]')
            or item.select_one('[class*="cont"]')
        )
        address = address_tag.get_text(strip=True) if address_tag else None

        text_content = item.get_text(separator=' ')
        phones = extract_phones(text_content)
        emails = extract_emails(text_content)

        categories = []
        cat_tags = (
            item.select('[class*="category"]')
            or item.select('[class*="product"]')
            or item.select('[class*="service"]')
        )
        for cat in cat_tags:
            text = cat.get_text(strip=True)
            if text:
                categories.append(text)

        return {
            'name': name,
            'website': website,
            'address': address,
            'phone': phones[0] if phones else None,
            'email': emails[0] if emails else None,
            'product_categories': categories,
            'source': 'justdial',
            'source_url': website,
            'city': 'Jaipur',
            'state': 'Rajasthan',
            'country': 'India',
        }

    def parse_company(self, raw: dict) -> dict:
        """Normalize the raw dict into Company model fields."""
        return {
            'name': raw.get('name'),
            'website': raw.get('website'),
            'email': raw.get('email'),
            'phone': raw.get('phone'),
            'address': raw.get('address'),
            'description': raw.get('description'),
            'product_categories': raw.get('product_categories', []),
            'city': raw.get('city', 'Jaipur'),
            'state': raw.get('state', 'Rajasthan'),
            'country': raw.get('country', 'India'),
            'source': 'justdial',
            'source_url': raw.get('source_url'),
            'raw_data': raw,
        }
