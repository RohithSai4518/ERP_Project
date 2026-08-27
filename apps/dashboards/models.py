from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel

class WidgetType(models.TextChoices):
    KPI_CARD = 'kpi_card', 'KPI Stat Card'
    LINE_CHART = 'line_chart', 'Line Trend Chart'
    BAR_CHART = 'bar_chart', 'Bar Comparison Chart'
    DONUT_CHART = 'donut_chart', 'Donut Distribution Chart'
    DATA_TABLE = 'data_table', 'Recent Records Table'

class DashboardWidget(TimeStampedModel):
    """
    Configurable dashboard metrics card or chart visualizer.
    """
    title = models.CharField(max_length=128)
    widget_type = models.CharField(max_length=32, choices=WidgetType.choices, default=WidgetType.KPI_CARD)
    module_code = models.CharField(max_length=32, help_text="e.g. finance, sales, hr, inventory, crm, support")
    position_order = models.PositiveSmallIntegerField(default=1)
    width_cols = models.PositiveSmallIntegerField(default=4, help_text="Bootstrap grid columns (1-12)")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Dashboard Widget"
        verbose_name_plural = "Dashboard Widgets"
        ordering = ['position_order', 'title']

    def __str__(self):
        return f"{self.title} ({self.get_widget_type_display()}) - {self.module_code}"
