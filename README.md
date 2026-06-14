# Jaipur Leads AI Platform

AI-powered B2B lead generation platform for handicraft manufacturers, exporters, and wholesalers in Jaipur, India.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Web Client                           │
│              (REST API / Django Dashboard)                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                        Nginx / Gunicorn                     │
│                     config.wsgi:application                  │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    Django Application                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Companies │  │  Leads   │  │ Outreach │  │   Scraper    │  │
│  │  App     │  │  App     │  │  App     │  │   App        │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                AI Engine (OpenAI/Gemini)              │   │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ │   │
│  │  │  Company     │ │  Pain Point  │ │  Outreach    │ │   │
│  │  │  Analyzer    │ │  Detector    │ │  Generator   │ │   │
│  │  └──────────────┘ └──────────────┘ └──────────────┘ │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────┬──────────────────────────────────┬────────────┘
               │                                  │
┌──────────────▼──────┐          ┌────────────────▼──────────┐
│   PostgreSQL 15     │          │     Redis 7 (Celery)      │
│   jaipur_leads DB   │          │   Broker + Result Backend │
└─────────────────────┘          └───────────────────────────┘
               │                                  │
┌──────────────▼──────────────────────────────────▼──────────┐
│                    Celery Workers                           │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐   │
│  │  Scraper     │ │  Enrichment  │ │  AI Analysis     │   │
│  │  Worker      │ │  Worker      │ │  Worker          │   │
│  └──────────────┘ └──────────────┘ └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Features

- **Automated Scraping**: Extract handicraft business data from IndiaMart, JustDial, and company websites
- **AI-Powered Lead Scoring**: GPT-4o/Gemini analysis with pain point detection and opportunity identification
- **Personalized Outreach**: AI-generated email/WhatsApp messages with business-specific hooks
- **Dashboard**: Real-time KPI tracking, lead management, and campaign monitoring
- **Celery Task Pipeline**: Async scraping, enrichment, and AI analysis with beat scheduling

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (for PostgreSQL, Redis, Celery)

### Setup

1. Clone and enter the project:
   ```bash
   git clone <repo-url> meld_llm_fusion
   cd meld_llm_fusion
   ```

2. Copy environment file:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. Start infrastructure services:
   ```bash
   docker-compose -f docker/docker-compose.yml up -d db redis
   ```

4. Create virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements/development.txt
   ```

5. Run migrations:
   ```bash
   python manage.py migrate
   ```

6. Create a superuser:
   ```bash
   python manage.py createsuperuser
   ```

7. Start development server:
   ```bash
   python manage.py runserver
   ```

8. Start Celery worker (in separate terminal):
   ```bash
   celery -A config.celery worker --loglevel=info
   ```

9. Start Celery beat (in separate terminal):
   ```bash
   celery -A config.celery beat --loglevel=info
   ```

Access the app at http://localhost:8000

### Docker (Full Stack)

```bash
docker-compose -f docker/docker-compose.yml up -d
```

Services:
- **Web**: http://localhost:8000
- **Flower (Celery Monitor)**: http://localhost:5555
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| SECRET_KEY | (required) | Django secret key |
| DEBUG | False | Debug mode |
| DB_NAME | jaipur_leads | PostgreSQL database name |
| DB_USER | jaipur_user | PostgreSQL user |
| DB_PASSWORD | jaipur_pass | PostgreSQL password |
| DB_HOST | db | PostgreSQL host |
| DB_PORT | 5432 | PostgreSQL port |
| REDIS_URL | redis://redis:6379/0 | Redis connection URL |
| OPENAI_API_KEY | (optional) | OpenAI API key for GPT-4o |
| GEMINI_API_KEY | (optional) | Google Gemini API key |
| ALLOWED_HOSTS | localhost,127.0.0.1 | Django allowed hosts |
| CORS_ALLOWED_ORIGINS | http://localhost:8000 | CORS origins |
| CELERY_BROKER_URL | redis://redis:6379/0 | Celery broker |
| CELERY_RESULT_BACKEND | redis://redis:6379/0 | Celery result backend |

## API Endpoints

### Authentication
- `POST /api/v1/auth/token/` — Obtain JWT token
- `POST /api/v1/auth/token/refresh/` — Refresh JWT token

### Companies
- `GET /api/v1/companies/` — List (filterable by city, source, is_verified)
- `POST /api/v1/companies/` — Create
- `GET /api/v1/companies/{id}/` — Detail
- `PUT/PATCH /api/v1/companies/{id}/` — Update
- `DELETE /api/v1/companies/{id}/` — Delete
- `POST /api/v1/companies/{id}/enrich/` — Trigger website enrichment
- `GET /api/v1/companies/export/` — CSV export

### Leads
- `GET /api/v1/leads/` — List (filterable by status, priority, score)
- `GET /api/v1/leads/{id}/` — Detail
- `PATCH /api/v1/leads/{id}/` — Update status/notes
- `POST /api/v1/leads/{id}/analyze/` — AI analysis
- `POST /api/v1/leads/bulk-analyze/` — Batch AI analysis
- `GET /api/v1/leads/export/` — CSV export
- `GET /api/v1/leads/stats/` — Aggregate statistics

### Scraper
- `POST /api/v1/scraper/run/` — Trigger scrape (body: {source, queries[]})
- `GET /api/v1/scraper/jobs/` — List scrape jobs
- `GET /api/v1/scraper/jobs/{task_id}/` — Job status

### Outreach
- `GET /api/v1/outreach/campaigns/` — List campaigns
- `POST /api/v1/outreach/campaigns/` — Create campaign
- `GET /api/v1/outreach/campaigns/{id}/` — Campaign detail
- `POST /api/v1/outreach/campaigns/{id}/generate/` — Generate messages
- `GET /api/v1/outreach/messages/` — List messages
- `GET /api/v1/outreach/messages/{id}/` — Message detail
- `PATCH /api/v1/outreach/messages/{id}/mark-sent/` — Mark as sent
- `GET /api/v1/outreach/stats/` — Performance stats

### AI Engine
- `POST /api/v1/ai/analyze-company/` — Analyze a company/lead
- `POST /api/v1/ai/generate-outreach/` — Generate outreach message
- `POST /api/v1/ai/batch-analyze/` — Batch analyze companies

### Dashboard (Server-rendered)
- `GET /api/v1/dashboard/` — KPI overview
- `GET /api/v1/dashboard/leads/` — Lead management
- `GET /api/v1/dashboard/companies/` — Company list
- `GET /api/v1/dashboard/outreach/` — Campaign management

### API Documentation
- `GET /api/v1/schema/` — OpenAPI schema
- `GET /api/v1/docs/` — Swagger UI

## Scraping

```bash
# Trigger IndiaMart scrape
curl -X POST http://localhost:8000/api/v1/scraper/run/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"source": "indiamart", "queries": ["handicraft manufacturer jaipur", "block print exporter jaipur"]}'
```

## Celery Beat Schedule

The system includes automatic daily scraping:
- IndiaMart: handicraft, block print, blue pottery, gemstone, carpet, textile queries
- JustDial: handicraft manufacturers, exporters, wholesalers
- Runs daily at midnight Asia/Kolkata

## Testing

```bash
pytest
```

## Tech Stack

- **Backend**: Django 4.2, DRF 3.14
- **Database**: PostgreSQL 15
- **Task Queue**: Celery 5.3 + Redis 7
- **AI**: OpenAI GPT-4o, Google Gemini 1.5 Pro
- **Frontend**: Tailwind CSS, Chart.js
- **Auth**: JWT (SimpleJWT)
- **Container**: Docker + Docker Compose
