import re
import logging
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from .base import BaseScraper
from core.utils import extract_emails, extract_phones

logger = logging.getLogger('scraper')

CONTACT_PAGE_PATTERNS = re.compile(
    r'(contact|about|contact-us|about-us|reach|get-in-touch)',
    re.IGNORECASE,
)
EXPORT_PATTERNS = re.compile(
    r'(export|international|we ship|worldwide|global|overseas|ship abroad)',
    re.IGNORECASE,
)
EXPORT_MARKET_PATTERNS = re.compile(
    r'(USA|UK|UAE|Europe|Australia|Canada|Germany|France|Italy|Spain|'
    r'Middle East|South Africa|Brazil|Japan|China|Singapore|Malaysia)',
    re.IGNORECASE,
)
SOCIAL_LINKS = {'facebook.com', 'instagram.com', 'linkedin.com', 'twitter.com'}


class WebsiteScraper(BaseScraper):
    """Scrape a company's own website for enrichment data."""

    def scrape_company(self, url: str) -> dict:
        """Scrape a company website and return enriched data."""
        result = {
            'emails': [],
            'phones': [],
            'address': None,
            'product_categories': [],
            'description': None,
            'export_markets': [],
            'social_links': {},
        }

        if not url:
            return result

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        homepage = self.fetch(url)
        if homepage is None:
            return result

        soup = BeautifulSoup(homepage.text, 'html.parser')

        self._extract_contact_info(soup, result)
        self._extract_description(soup, result)
        self._extract_categories(soup, result)
        self._extract_export_info(soup, result)
        self._extract_social_links(soup, result)

        contact_page = self._find_and_scrape_contact_page(url, soup)
        if contact_page:
            self._extract_contact_info(contact_page, result)
            self._extract_export_info(contact_page, result)

        result['emails'] = list(set(result['emails']))
        result['phones'] = list(set(result['phones']))
        result['export_markets'] = list(set(result['export_markets']))

        return result

    def _extract_contact_info(self, soup: BeautifulSoup, result: dict) -> None:
        """Extract emails and phone numbers from page content."""
        page_text = soup.get_text(separator=' ')
        result['emails'].extend(extract_emails(page_text))
        result['phones'].extend(extract_phones(page_text))

        schema_scripts = soup.select('script[type="application/ld+json"]')
        for script in schema_scripts:
            try:
                import json
                data = json.loads(script.string)
                self._parse_schema_address(data, result)
            except (json.JSONDecodeError, AttributeError):
                continue

        mailto_links = soup.select('a[href^="mailto:"]')
        for link in mailto_links:
            email = link['href'].replace('mailto:', '').split('?')[0]
            if email:
                result['emails'].append(email)

    def _parse_schema_address(self, data: dict, result: dict) -> None:
        """Extract address from schema.org JSON-LD data."""
        if isinstance(data, list):
            for item in data:
                self._parse_schema_address(item, result)
            return

        if 'address' in data:
            address = data['address']
            if isinstance(address, dict):
                parts = []
                for key in ('streetAddress', 'addressLocality', 'addressRegion',
                            'postalCode', 'addressCountry'):
                    if address.get(key):
                        parts.append(address[key])
                if parts:
                    result['address'] = ', '.join(parts)

    def _extract_description(self, soup: BeautifulSoup, result: dict) -> None:
        """Extract company description from meta tags or about section."""
        meta_desc = soup.select_one('meta[name="description"]')
        if meta_desc and meta_desc.get('content'):
            result['description'] = meta_desc['content']

        og_desc = soup.select_one('meta[property="og:description"]')
        if og_desc and og_desc.get('content'):
            result['description'] = result['description'] or og_desc['content']

    def _extract_categories(self, soup: BeautifulSoup, result: dict) -> None:
        """Extract product categories from meta keywords, nav, and headings."""
        meta_keys = soup.select_one('meta[name="keywords"]')
        if meta_keys and meta_keys.get('content'):
            keywords = [k.strip() for k in meta_keys['content'].split(',')]
            result['product_categories'].extend(keywords[:10])

        nav_headings = soup.select('nav a, nav span, h1, h2')
        for tag in nav_headings:
            text = tag.get_text(strip=True)
            if text and len(text) < 100:
                result['product_categories'].append(text)

    def _extract_export_info(self, soup: BeautifulSoup, result: dict) -> None:
        """Extract export-related information from page content."""
        page_text = soup.get_text(separator=' ')
        if EXPORT_PATTERNS.search(page_text):
            markets = EXPORT_MARKET_PATTERNS.findall(page_text)
            result['export_markets'].extend(markets)

    def _extract_social_links(self, soup: BeautifulSoup, result: dict) -> None:
        """Extract social media profile links."""
        for link in soup.select('a[href]'):
            href = link['href']
            for domain in SOCIAL_LINKS:
                if domain in href:
                    result['social_links'][domain.split('.')[0]] = href

    def _find_and_scrape_contact_page(self, base_url: str, soup: BeautifulSoup):
        """Find the contact page URL and scrape it."""
        for link in soup.select('a[href]'):
            href = link['href']
            if CONTACT_PAGE_PATTERNS.search(href):
                full_url = urljoin(base_url, href)
                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                    return self.fetch(full_url)
        return None

    def parse_company(self, raw: dict) -> dict:
        """Passthrough parse for website scraper results."""
        return raw

    def scrape(self, query: str) -> list[dict]:
        """Not used for directory scraping; use scrape_company instead."""
        raise NotImplementedError('Use scrape_company() for website scraping')
