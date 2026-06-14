import uuid
import logging
from django.db import models
from django.contrib.postgres.fields import ArrayField

logger = logging.getLogger(__name__)


class Company(models.Model):
    """A handicraft manufacturer, exporter, or wholesaler company in Jaipur."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    website = models.URLField(unique=True, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=50, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    city = models.CharField(max_length=100, default='Jaipur')
    state = models.CharField(max_length=100, default='Rajasthan')
    country = models.CharField(max_length=100, default='India')
    pincode = models.CharField(max_length=20, null=True, blank=True)
    product_categories = ArrayField(
        models.CharField(max_length=200), default=list, blank=True
    )
    description = models.TextField(null=True, blank=True)
    export_markets = ArrayField(
        models.CharField(max_length=200), null=True, blank=True, default=list
    )
    certifications = ArrayField(
        models.CharField(max_length=200), null=True, blank=True, default=list
    )
    annual_turnover_range = models.CharField(max_length=100, null=True, blank=True)
    employee_count_range = models.CharField(max_length=100, null=True, blank=True)
    founded_year = models.IntegerField(null=True, blank=True)
    gstin = models.CharField(max_length=50, null=True, blank=True)
    source = models.CharField(max_length=100, db_index=True)
    source_url = models.URLField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    verification_date = models.DateTimeField(null=True, blank=True)
    raw_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'companies'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['website']),
            models.Index(fields=['name']),
            models.Index(fields=['city']),
            models.Index(fields=['source']),
        ]

    def __str__(self) -> str:
        return self.name


class Contact(models.Model):
    """A contact person associated with a company."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name='contacts'
    )
    name = models.CharField(max_length=255)
    designation = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=50, null=True, blank=True)
    linkedin_url = models.URLField(null=True, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_primary', 'name']
        indexes = [
            models.Index(fields=['company', 'is_primary']),
        ]

    def __str__(self) -> str:
        return f'{self.name} @ {self.company.name}'
