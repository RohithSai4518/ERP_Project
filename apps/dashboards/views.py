from django.shortcuts import render
from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from .services import DashboardAnalyticsEngine

class MainDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboards/main_dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['metrics'] = DashboardAnalyticsEngine.get_executive_summary()
        ctx['charts'] = DashboardAnalyticsEngine.get_sales_charts_data()
        return ctx

class DashboardChartsApiView(LoginRequiredMixin, View):
    """API endpoint providing live JSON for Chart.js rendering."""
    def get(self, request):
        data = DashboardAnalyticsEngine.get_sales_charts_data()
        return JsonResponse(data)
