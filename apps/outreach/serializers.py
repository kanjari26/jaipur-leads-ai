from rest_framework import serializers
from .models import OutreachCampaign, OutreachMessage


class OutreachCampaignListSerializer(serializers.ModelSerializer):
    message_count = serializers.SerializerMethodField()
    sent_count = serializers.SerializerMethodField()

    class Meta:
        model = OutreachCampaign
        fields = (
            'id', 'name', 'campaign_type', 'status',
            'message_count', 'sent_count', 'created_by', 'created_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_sent_count(self, obj):
        return obj.messages.filter(status='SENT').count()


class OutreachCampaignDetailSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = OutreachCampaign
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class OutreachCampaignCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutreachCampaign
        fields = (
            'name', 'description', 'campaign_type', 'status',
            'target_product_categories', 'target_export_markets',
            'ai_model_used', 'system_prompt',
        )


class OutreachMessageListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='lead.company.name', read_only=True)
    campaign_name = serializers.CharField(source='campaign.name', read_only=True)

    class Meta:
        model = OutreachMessage
        fields = (
            'id', 'company_name', 'campaign_name', 'subject',
            'status', 'sent_at', 'created_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')


class OutreachMessageDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = OutreachMessage
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class MarkSentSerializer(serializers.Serializer):
    sent_at = serializers.DateTimeField(required=False)
