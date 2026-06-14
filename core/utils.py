import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

PHONE_REGEX = re.compile(
    r'(?:\+?91[-\s]?)?(?:[6-9]\d{9}|\d{5}[-\s]?\d{5})'
)
EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')


def extract_emails(text: str) -> list[str]:
    """Extract all email addresses from a text string."""
    return list(set(EMAIL_REGEX.findall(text or '')))


def extract_phones(text: str) -> list[str]:
    """Extract all Indian phone numbers from a text string."""
    return list(set(PHONE_REGEX.findall(text or '')))


def clean_phone(phone: str) -> Optional[str]:
    """Normalize a phone number to a standard format."""
    cleaned = re.sub(r'[^0-9+]', '', phone)
    if cleaned.startswith('+91') and len(cleaned) == 13:
        return cleaned
    if cleaned.startswith('91') and len(cleaned) == 12:
        return f'+{cleaned}'
    if len(cleaned) == 10 and cleaned.startswith(('6', '7', '8', '9')):
        return f'+91{cleaned}'
    return None


def extract_domain(url: str) -> Optional[str]:
    """Extract the domain name from a URL."""
    match = re.match(r'(?:https?://)?(?:www\.)?([^/]+)', url)
    return match.group(1) if match else None
