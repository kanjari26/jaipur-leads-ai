import uuid
import logging
from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import ArrayField
from apps.companies.models import Company

logger = logging.getLogger(__name__)
User = get_user_model()


class Lead(models.Model):
    """A qualified lead derived from a company, enriched with AI analysis."""

    class Status(models.TextChoices):
        NEW = 'NEW', 'New'
        ENRICHED = 'ENRICHED', 'Enriched'
        ANALYZED = 'ANALYZED', 'Analyzed'
        CONTACTED = 'CONTACTED', 'Contacted'
        REPLIED = 'REPLIED', 'Replied'
        CONVERTED = 'CONVERTED', 'Converted'
        DISQUALIFIED = 'DISQUALIFIED', 'Disqualified'

    class Priority(models.TextChoices):
        HIGH = 'HIGH', 'High'
        MEDIUM = 'MEDIUM', 'Medium'
        LOW = 'LOW', 'Low'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.OneToOneField(
        Company, on_delete=models.CASCADE, related_name='lead'
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW, db_index=True
    )
    score = models.IntegerField(null=True, blank=True, db_index=True)
    score_reason = models.TextField(null=True, blank=True)
    pain_points = ArrayField(
        models.CharField(max_length=300), null=True, blank=True, default=list
    )
    ai_opportunities = models.JSONField(null=True, blank=True, default=list)
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.MEDIUM
    )
    assigned_to = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_leads'
    )
    notes = models.TextField(null=True, blank=True)
    last_contacted_at = models.DateTimeField(null=True, blank=True)
    next_followup_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-score', '-created_at']
        indexes = [
            models.Index(fields=['status', 'score']),
            models.Index(fields=['priority']),
            models.Index(fields=['assigned_to']),
        ]

    def __str__(self) -> str:
        return f'Lead: {self.company.name} ({self.status})'

    def save(self, *args, **kwargs):
        if self.score is not None:
            if self.score >= 70:
                self.priority = Lead.Priority.HIGH
            elif self.score >= 40:
                self.priority = Lead.Priority.MEDIUM
            else:
                self.priority = Lead.Priority.LOW
        super().save(*args, **kwargs)
