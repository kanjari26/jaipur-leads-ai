from rest_framework import serializers
from .models import Lead


class LeadListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    company_website = serializers.URLField(source='company.website', read_only=True)
    company_city = serializers.CharField(source='company.city', read_only=True)

    class Meta:
        model = Lead
        fields = (
            'id', 'company_name', 'company_website', 'company_city',
            'status', 'score', 'priority', 'assigned_to',
            'last_contacted_at', 'next_followup_at', 'created_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')


class LeadDetailSerializer(serializers.ModelSerializer):
    company = serializers.SerializerMethodField()
    outreach_messages = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'score', 'priority')

    def get_company(self, obj):
        from apps.companies.serializers import CompanyDetailSerializer
        return CompanyDetailSerializer(obj.company).data

    def get_outreach_messages(self, obj):
        messages = obj.outreach_messages.select_related('campaign').all()
        return [
            {
                'id': str(m.id),
                'campaign': m.campaign.name,
                'subject': m.subject,
                'body_preview': m.body[:200] if m.body else None,
                'status': m.status,
            }
            for m in messages
        ]


class LeadUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ('status', 'priority', 'notes', 'assigned_to', 'next_followup_at')
