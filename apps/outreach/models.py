import uuid
import logging
from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import ArrayField
from apps.leads.models import Lead

logger = logging.getLogger(__name__)
User = get_user_model()


class OutreachCampaign(models.Model):
    """A campaign that groups outreach messages for a target audience."""

    class CampaignType(models.TextChoices):
        EMAIL = 'EMAIL', 'Email'
        WHATSAPP = 'WHATSAPP', 'WhatsApp'
        LINKEDIN = 'LINKEDIN', 'LinkedIn'

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ACTIVE = 'ACTIVE', 'Active'
        PAUSED = 'PAUSED', 'Paused'
        COMPLETED = 'COMPLETED', 'Completed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    campaign_type = models.CharField(
        max_length=20, choices=CampaignType.choices, default=CampaignType.EMAIL
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    target_product_categories = ArrayField(
        models.CharField(max_length=200), null=True, blank=True, default=list
    )
    target_export_markets = ArrayField(
        models.CharField(max_length=200), null=True, blank=True, default=list
    )
    ai_model_used = models.CharField(max_length=100, default='gpt-4o')
    system_prompt = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='outreach_campaigns'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return self.name


class OutreachMessage(models.Model):
    """An AI-generated personalized outreach message for a specific lead."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SENT = 'SENT', 'Sent'
        OPENED = 'OPENED', 'Opened'
        REPLIED = 'REPLIED', 'Replied'
        BOUNCED = 'BOUNCED', 'Bounced'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(
        OutreachCampaign, on_delete=models.CASCADE, related_name='messages'
    )
    lead = models.ForeignKey(
        Lead, on_delete=models.CASCADE, related_name='outreach_messages'
    )
    subject = models.CharField(max_length=500, null=True, blank=True)
    body = models.TextField()
    personalization_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    replied_at = models.DateTimeField(null=True, blank=True)
    ai_model_used = models.CharField(max_length=100, default='gpt-4o')
    generation_prompt = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['lead', 'campaign']),
        ]

    def __str__(self) -> str:
        return f'Msg to {self.lead.company.name} ({self.status})'
