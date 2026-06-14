import logging
from typing import Optional
from celery import shared_task, chain, group
from django.db import transaction

from .scrapers.indiamart import IndiaMartScraper
from .scrapers.justdial import JustDialScraper
from .scrapers.website_scraper import WebsiteScraper
from apps.companies.models import Company

logger = logging.getLogger('scraper')

SCRAPER_REGISTRY = {
    'indiamart': IndiaMartScraper,
    'justdial': JustDialScraper,
}


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_directory_task(self, source: str, queries: list[str]) -> dict:
    """Scrape a directory source for multiple queries and save companies to DB."""
    scraper_class = SCRAPER_REGISTRY.get(source)
    if not scraper_class:
        error_msg = f'Unknown scraper source: {source}'
        logger.error(error_msg)
        return {'source': source, 'status': 'error', 'error': error_msg}

    scraper = scraper_class()
    total_saved = 0
    total_found = 0
    errors = []

    for query in queries:
        try:
            raw_results = scraper.scrape(query)
            total_found += len(raw_results)
            for raw in raw_results:
                try:
                    save_company_from_scraper.delay(scraper.parse_company(raw))
                    total_saved += 1
                except Exception as e:
                    errors.append(str(e))
                    logger.error(f'Failed to queue save for {raw.get("name")}: {e}')
        except Exception as e:
            errors.append(f'Query "{query}": {e}')
            logger.error(f'Scrape failed for query "{query}" from {source}: {e}')

    result = {
        'source': source,
        'queries': queries,
        'total_found': total_found,
        'total_queued': total_saved,
        'errors': errors,
        'status': 'completed',
    }
    logger.info(f'Scrape task complete: {result}')
    return result


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def save_company_from_scraper(self, company_data: dict) -> Optional[str]:
    """Save a scraped company dict to the database, avoiding duplicates."""
    website = company_data.get('website')
    name = company_data.get('name')

    if not name:
        logger.warning('Skipping company with no name')
        return None

    try:
        with transaction.atomic():
            if website:
                existing = Company.objects.filter(website=website).first()
                if existing:
                    logger.info(f'Company already exists: {name} ({website})')
                    existing.raw_data = company_data.get('raw_data', {})
                    existing.save(update_fields=['raw_data', 'updated_at'])
                    return str(existing.id)

            company = Company.objects.create(**company_data)
            logger.info(f'Created company: {company.name} (id={company.id})')
            return str(company.id)
    except Exception as e:
        logger.error(f'Failed to save company {name}: {e}')
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def enrich_company_website_task(self, company_id: str) -> dict:
    """Scrape a company's website for enrichment data and update the company record."""
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        logger.error(f'Company {company_id} not found')
        return {'company_id': company_id, 'status': 'error', 'error': 'not_found'}

    if not company.website:
        logger.warning(f'Company {company.name} has no website')
        return {'company_id': company_id, 'status': 'skipped', 'reason': 'no_website'}

    scraper = WebsiteScraper()
    enriched = scraper.scrape_company(company.website)

    updated_fields = []
    if enriched['emails'] and not company.email:
        company.email = enriched['emails'][0]
        updated_fields.append('email')
    if enriched['phones'] and not company.phone:
        company.phone = enriched['phones'][0]
        updated_fields.append('phone')
    if enriched['address'] and not company.address:
        company.address = enriched['address']
        updated_fields.append('address')
    if enriched['description'] and not company.description:
        company.description = enriched['description']
        updated_fields.append('description')
    if enriched['export_markets']:
        company.export_markets = list(
            set(company.export_markets or []) | set(enriched['export_markets'])
        )
        updated_fields.append('export_markets')
    if enriched['product_categories']:
        company.product_categories = list(
            set(company.product_categories or []) | set(enriched['product_categories'])
        )
        updated_fields.append('product_categories')

    if updated_fields:
        company.raw_data['website_enriched'] = enriched
        updated_fields.append('raw_data')
        company.save(update_fields=updated_fields + ['updated_at'])
        logger.info(f'Enriched company {company.name}: updated {updated_fields}')
    else:
        logger.info(f'No new data from website for {company.name}')

    return {
        'company_id': company_id,
        'status': 'completed',
        'fields_updated': updated_fields,
    }


@shared_task(bind=True)
def bulk_scrape_task(self, queries: list[dict]) -> list[dict]:
    """Chain multiple scrape tasks. Each dict: {source: str, queries: list[str]}."""
    tasks = []
    for item in queries:
        tasks.append(scrape_directory_task.s(item['source'], item['queries']))
    job = group(tasks)
    result = job.apply_async()
    return result.get()
