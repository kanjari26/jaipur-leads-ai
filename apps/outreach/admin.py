from django.contrib import admin
from .models import OutreachCampaign, OutreachMessage


class OutreachMessageInline(admin.TabularInline):
    model = OutreachMessage
    extra = 0
    fields = ('lead', 'subject', 'status', 'sent_at')
    readonly_fields = ('lead', 'subject', 'body', 'status', 'sent_at')


@admin.register(OutreachCampaign)
class OutreachCampaignAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'campaign_type', 'status', 'created_by', 'created_at'
    )
    list_filter = ('campaign_type', 'status')
    search_fields = ('name', 'description')
    inlines = [OutreachMessageInline]
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(OutreachMessage)
class OutreachMessageAdmin(admin.ModelAdmin):
    list_display = (
        'lead', 'campaign', 'subject_preview', 'status', 'sent_at', 'created_at'
    )
    list_filter = ('status', 'campaign')
    search_fields = ('subject', 'body', 'lead__company__name')
    readonly_fields = ('id', 'created_at', 'updated_at')

    def subject_preview(self, obj):
        return (obj.subject[:60] + '...') if obj.subject and len(obj.subject) > 60 else obj.subject
    subject_preview.short_description = 'Subject'
