from django.contrib import admin
from .models import SequenceGenerator

@admin.register(SequenceGenerator)
class SequenceGeneratorAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'prefix', 'next_number', 'padding', 'reset_frequency', 'last_year', 'updated_at')
    search_fields = ('code', 'name', 'prefix')
    list_filter = ('reset_frequency', 'include_year', 'include_month')
    readonly_fields = ('created_at', 'updated_at')
