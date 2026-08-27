from django.contrib import admin
from .models import DashboardWidget

@admin.register(DashboardWidget)
class DashboardWidgetAdmin(admin.ModelAdmin):
    list_display = ('title', 'widget_type', 'module_code', 'position_order', 'width_cols', 'is_active')
    list_filter = ('widget_type', 'module_code', 'is_active')
