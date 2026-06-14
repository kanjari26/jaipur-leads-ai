from django.contrib import admin
from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        'company', 'status', 'score', 'priority', 'assigned_to', 'created_at'
    )
    list_filter = ('status', 'priority', 'score')
    search_fields = ('company__name', 'notes', 'score_reason')
    readonly_fields = ('id', 'created_at', 'updated_at')
    autocomplete_fields = ('company', 'assigned_to')
    fieldsets = (
        ('Lead Info', {
            'fields': ('company', 'status', 'score', 'score_reason', 'priority')
        }),
        ('AI Analysis', {
            'fields': ('pain_points', 'ai_opportunities')
        }),
        ('Assignment', {
            'fields': ('assigned_to', 'notes')
        }),
        ('Timeline', {
            'fields': (
                'last_contacted_at', 'next_followup_at',
                'created_at', 'updated_at'
            )
        }),
    )
