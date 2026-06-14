from rest_framework import serializers
from .models import Company, Contact


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class CompanyListSerializer(serializers.ModelSerializer):
    lead_status = serializers.SerializerMethodField()
    contact_count = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = (
            'id', 'name', 'website', 'email', 'phone', 'city', 'state',
            'product_categories', 'source', 'is_verified', 'lead_status',
            'contact_count', 'created_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_lead_status(self, obj):
        lead = getattr(obj, 'lead', None)
        return lead.status if lead else None

    def get_contact_count(self, obj):
        return obj.contacts.count()


class CompanyDetailSerializer(serializers.ModelSerializer):
    contacts = ContactSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class CompanyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = (
            'name', 'website', 'email', 'phone', 'address', 'city', 'state',
            'country', 'pincode', 'product_categories', 'description',
            'export_markets', 'certifications', 'annual_turnover_range',
            'employee_count_range', 'founded_year', 'gstin', 'source',
            'source_url',
        )

    def validate_website(self, value):
        if value:
            from core.utils import extract_domain
            domain = extract_domain(value)
            if not domain:
                raise serializers.ValidationError('Invalid website URL.')
        return value
