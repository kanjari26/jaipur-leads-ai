import time
import random
import logging
from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger('scraper')

USER_AGENTS = [
    'JaipurLeadsBot/1.0 (+https://yoursite.com/bot)',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
]

ROBOTS_CACHE: dict[str, bool] = {}


class BaseScraper(ABC):
    """Abstract base scraper with shared HTTP session, rate limiting, and retry logic."""

    BASE_DELAY = 2.5
    MAX_RETRIES = 3
    RETRY_BACKOFF_FACTOR = 2.0

    def __init__(self):
        self.session = self._build_session()
        self._last_request_time = 0.0

    def _build_session(self) -> requests.Session:
        """Build a requests session with retry strategy."""
        session = requests.Session()
        retry_strategy = Retry(
            total=self.MAX_RETRIES,
            backoff_factor=self.RETRY_BACKOFF_FACTOR,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=['GET'],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount('https://', adapter)
        session.mount('http://', adapter)
        return session

    def get_headers(self) -> dict:
        """Return headers with a random User-Agent to avoid detection."""
        return {
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
        }

    def respect_rate_limit(self) -> None:
        """Sleep between requests with jitter to avoid rate limiting."""
        elapsed = time.time() - self._last_request_time
        delay = self.BASE_DELAY + random.uniform(0.5, 1.5)
        if elapsed < delay:
            sleep_time = delay - elapsed
            logger.debug(f'Rate limiting: sleeping {sleep_time:.2f}s')
            time.sleep(sleep_time)
        self._last_request_time = time.time()

    def is_allowed_by_robots(self, url: str) -> bool:
        """Check robots.txt before scraping a URL. Results are cached per domain."""
        parsed = urlparse(url)
        robots_url = f'{parsed.scheme}://{parsed.netloc}/robots.txt'

        if robots_url in ROBOTS_CACHE:
            return ROBOTS_CACHE[robots_url]

        try:
            rp = RobotFileParser()
            rp.set_url(robots_url)
            rp.read()
            allowed = rp.can_fetch('JaipurLeadsBot/1.0', url)
            ROBOTS_CACHE[robots_url] = allowed
            if not allowed:
                logger.warning(f'robots.txt disallows scraping: {url}')
            return allowed
        except Exception as e:
            logger.warning(f'Could not fetch robots.txt for {url}: {e}')
            return True

    def fetch(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Fetch a URL with rate limiting, robots check, and error handling."""
        if not self.is_allowed_by_robots(url):
            return None

        self.respect_rate_limit()

        headers = self.get_headers()
        if 'headers' in kwargs:
            headers.update(kwargs.pop('headers'))

        try:
            response = self.session.get(url, headers=headers, timeout=30, **kwargs)
            response.raise_for_status()
            logger.info(f'Fetched {url} -> {response.status_code}')
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f'Failed to fetch {url}: {e}')
            return None

    @abstractmethod
    def scrape(self, query: str) -> list[dict]:
        """Scrape a directory for companies matching the query. Returns list of raw dicts."""
        pass

    @abstractmethod
    def parse_company(self, raw: dict) -> dict:
        """Normalize a raw scraped company dict into fields matching the Company model."""
        pass
