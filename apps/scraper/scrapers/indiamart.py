import re
import logging
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .base import BaseScraper
from core.utils import extract_emails, extract_phones

logger = logging.getLogger('scraper')


class IndiaMartScraper(BaseScraper):
    """Scraper for IndiaMart handicraft supplier listings in Jaipur."""

    SEARCH_URL = 'https://www.indiamart.com/search/'

    def scrape(self, query: str) -> list[dict]:
        """Scrape IndiaMart search results for a given query."""
        results = []
        params = {'q': query, 'city': 'Jaipur'}
        response = self.fetch(self.SEARCH_URL, params=params)

        if response is None:
            logger.warning(f'No response for query: {query}')
            return results

        soup = BeautifulSoup(response.text, 'html.parser')
        listings = soup.select('[class*="card"]') or soup.select('[class*="listing"]') or soup.select('li')

        for item in listings:
            raw = self._extract_listing(item, query)
            if raw.get('name'):
                results.append(raw)

        logger.info(f'IndiaMart: scraped {len(results)} companies for query "{query}"')
        return results

    def _extract_listing(self, item, query: str) -> dict:
        """Extract raw data from a single IndiaMart listing element."""
        name_tag = item.select_one('a[href*="company"]') or item.select_one('h2 a') or item.select_one('strong a')
        name = name_tag.get_text(strip=True) if name_tag else None

        website_tag = item.select_one('a[href*="indiamart.com"]')
        website = None
        if website_tag and website_tag.get('href'):
            website = urljoin('https://www.indiamart.com', website_tag['href'])

        desc_tag = item.select_one('p') or item.select_one('[class*="desc"]')
        description = desc_tag.get_text(strip=True) if desc_tag else None

        phone_text = item.get_text(separator=' ')
        phones = extract_phones(phone_text)
        emails = extract_emails(phone_text)

        categories = []
        cat_tags = item.select('[class*="category"]') or item.select('[class*="product"]')
        for cat in cat_tags:
            text = cat.get_text(strip=True)
            if text:
                categories.append(text)

        rating_tag = item.select_one('[class*="rating"]')
        rating = None
        if rating_tag:
            rating_text = rating_tag.get_text(strip=True)
            rating_match = re.search(r'([\d.]+)', rating_text)
            if rating_match:
                rating = float(rating_match.group(1))

        return {
            'name': name,
            'website': website,
            'description': description,
            'phone': phones[0] if phones else None,
            'email': emails[0] if emails else None,
            'product_categories': categories,
            'rating': rating,
            'source': 'indiamart',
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
            'description': raw.get('description'),
            'product_categories': raw.get('product_categories', []),
            'city': raw.get('city', 'Jaipur'),
            'state': raw.get('state', 'Rajasthan'),
            'country': raw.get('country', 'India'),
            'source': 'indiamart',
            'source_url': raw.get('source_url'),
            'raw_data': raw,
        }
