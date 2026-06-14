from django.contrib import admin
from .models import Company, Contact


class ContactInline(admin.TabularInline):
    model = Contact
    extra = 0
    fields = ('name', 'designation', 'email', 'phone', 'is_primary')


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'city', 'source', 'is_verified', 'created_at'
    )
    list_filter = ('source', 'is_verified', 'city', 'product_categories')
    search_fields = ('name', 'website', 'email', 'phone', 'description')
    inlines = [ContactInline]
    readonly_fields = ('id', 'created_at', 'updated_at')
    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'website', 'email', 'phone', 'address')
        }),
        ('Location', {
            'fields': ('city', 'state', 'country', 'pincode')
        }),
        ('Business Details', {
            'fields': (
                'product_categories', 'description', 'export_markets',
                'certifications', 'annual_turnover_range',
                'employee_count_range', 'founded_year', 'gstin'
            )
        }),
        ('Source & Verification', {
            'fields': ('source', 'source_url', 'is_verified', 'verification_date')
        }),
        ('Metadata', {
            'fields': ('id', 'raw_data', 'created_at', 'updated_at')
        }),
    )


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'designation', 'email', 'is_primary')
    list_filter = ('is_primary',)
    search_fields = ('name', 'email', 'company__name')
