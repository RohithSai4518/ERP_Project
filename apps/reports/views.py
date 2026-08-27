from django.shortcuts import render
from django.http import JsonResponse
from django.views.generic import View, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .services import ReportExportEngine
from .enterprise_analytics import ExecutiveAnalyticsService

class ReportsIndexView(LoginRequiredMixin, TemplateView):
    template_name = 'reports/index.html'

class ARAgingReportView(LoginRequiredMixin, View):
    template_name = 'reports/ar_aging.html'

    def get(self, request):
        data = ReportExportEngine.get_ar_aging_report()
        export_csv = request.GET.get('export') == 'csv'
        if export_csv:
            headers = ['Invoice #', 'Customer', 'Invoice Date', 'Due Date', 'Overdue Days', 'Total Amount', 'Balance Due', 'Bucket']
            rows = [
                [l['invoice_number'], l['customer'], l['invoice_date'], l['due_date'], l['overdue_days'], f"${l['total_amount']:,.2f}", f"${l['balance_due']:,.2f}", l['bucket']]
                for l in data['lines']
            ]
            return ReportExportEngine.generate_csv_response(headers, rows, 'AR_Aging_Report')

        return render(request, self.template_name, {'report': data})

class InventoryValuationReportView(LoginRequiredMixin, View):
    template_name = 'reports/inventory_valuation.html'

    def get(self, request):
        data = ReportExportEngine.get_inventory_valuation_report()
        export_csv = request.GET.get('export') == 'csv'
        if export_csv:
            headers = ['SKU', 'Product Name', 'Category', 'Warehouse', 'Qty On Hand', 'Unit Cost', 'Total Value']
            rows = [
                [l['sku'], l['name'], l['category'], l['warehouse'], str(l['on_hand']), f"${l['unit_cost']:,.2f}", f"${l['total_value']:,.2f}"]
                for l in data['lines']
            ]
            return ReportExportEngine.generate_csv_response(headers, rows, 'Inventory_Valuation_Report')

        return render(request, self.template_name, {'report': data})


class ExecutiveAnalyticsView(LoginRequiredMixin, TemplateView):
    template_name = 'reports/executive_analytics.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['snapshot'] = ExecutiveAnalyticsService.snapshot()
        return context


class ExecutiveAnalyticsApiView(LoginRequiredMixin, View):
    def get(self, request):
        snapshot = ExecutiveAnalyticsService.snapshot()
        snapshot['generated_at'] = snapshot['generated_at'].isoformat()
        return JsonResponse(snapshot)
