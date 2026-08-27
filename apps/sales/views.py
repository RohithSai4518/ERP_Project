from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum
from apps.core.services import NumberingSequenceService
from apps.inventory.models import Warehouse
from .models import (
    Quotation, QuotationItem, QuotationStatus,
    SalesOrder, SalesOrderItem, SOStatus,
    CustomerInvoice, CustomerInvoiceItem, InvoiceStatus,
    PaymentReceived
)
from .forms import QuotationForm, SalesOrderForm, CustomerInvoiceForm, PaymentReceivedForm
from .services import SalesWorkflowService

class QuotationListView(LoginRequiredMixin, ListView):
    model = Quotation
    template_name = 'sales/quotation_list.html'
    context_object_name = 'quotations'
    paginate_by = 25

    def get_queryset(self):
        qs = Quotation.objects.select_related('customer', 'sales_rep').all().order_by('-quotation_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(quotation_number__icontains=q) |
                Q(customer__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = QuotationStatus.choices
        return ctx

class QuotationDetailView(LoginRequiredMixin, DetailView):
    model = Quotation
    template_name = 'sales/quotation_detail.html'
    context_object_name = 'quotation'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['items'] = self.object.items.select_related('product').all()
        ctx['warehouses'] = Warehouse.objects.filter(is_active=True)
        return ctx

class QuotationCreateView(LoginRequiredMixin, CreateView):
    model = Quotation
    form_class = QuotationForm
    template_name = 'sales/quotation_form.html'

    def form_valid(self, form):
        quo = form.save(commit=False)
        quo.quotation_number = NumberingSequenceService.generate_next_code('quotation', custom_prefix='QUO-')
        quo.currency = quo.customer.currency
        quo.sales_rep = self.request.user
        quo.save()
        messages.success(self.request, f"Quotation '{quo.quotation_number}' created.")
        return redirect('sales:quotation_detail', pk=quo.pk)

class ConvertQuotationToOrderView(LoginRequiredMixin, View):
    def post(self, request, pk):
        quo = get_object_or_404(Quotation, pk=pk)
        wh_id = request.POST.get('warehouse')
        warehouse = get_object_or_404(Warehouse, pk=wh_id) if wh_id else Warehouse.objects.filter(is_default=True).first() or Warehouse.objects.first()

        so = SalesWorkflowService.convert_quotation_to_order(quo, warehouse, request.user)
        messages.success(request, f"Quotation converted to Sales Order '{so.so_number}'.")
        return redirect('sales:so_detail', pk=so.pk)

class SalesOrderListView(LoginRequiredMixin, ListView):
    model = SalesOrder
    template_name = 'sales/so_list.html'
    context_object_name = 'sales_orders'
    paginate_by = 25

    def get_queryset(self):
        qs = SalesOrder.objects.select_related('customer', 'warehouse', 'sales_rep').all().order_by('-order_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(so_number__icontains=q) |
                Q(customer__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = SOStatus.choices
        return ctx

class SalesOrderDetailView(LoginRequiredMixin, DetailView):
    model = SalesOrder
    template_name = 'sales/so_detail.html'
    context_object_name = 'so'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        so = self.object
        ctx['items'] = so.items.select_related('product').all()
        ctx['invoices'] = so.invoices.all()
        return ctx

class SalesOrderCreateView(LoginRequiredMixin, CreateView):
    model = SalesOrder
    form_class = SalesOrderForm
    template_name = 'sales/so_form.html'

    def form_valid(self, form):
        so = form.save(commit=False)
        so.so_number = NumberingSequenceService.generate_next_code('sales_order', custom_prefix='SO-')
        so.currency = so.customer.currency
        so.sales_rep = self.request.user
        so.status = SOStatus.CONFIRMED
        so.save()
        messages.success(self.request, f"Sales Order '{so.so_number}' created.")
        return redirect('sales:so_detail', pk=so.pk)

class FulfillSalesOrderView(LoginRequiredMixin, View):
    def post(self, request, pk):
        so = get_object_or_404(SalesOrder, pk=pk)
        try:
            SalesWorkflowService.fulfill_sales_order(so, user=request.user)
            messages.success(request, f"Sales Order '{so.so_number}' goods delivery processed. Stock updated.")
        except Exception as e:
            messages.error(request, f"Fulfillment error: {str(e)}")
        return redirect('sales:so_detail', pk=pk)

class InvoiceSalesOrderView(LoginRequiredMixin, View):
    def post(self, request, pk):
        so = get_object_or_404(SalesOrder, pk=pk)
        invoice = SalesWorkflowService.create_invoice_from_order(so)
        messages.success(request, f"Customer Invoice '{invoice.invoice_number}' created.")
        return redirect('sales:invoice_detail', pk=invoice.pk)

class CustomerInvoiceListView(LoginRequiredMixin, ListView):
    model = CustomerInvoice
    template_name = 'sales/invoice_list.html'
    context_object_name = 'invoices'
    paginate_by = 25

    def get_queryset(self):
        qs = CustomerInvoice.objects.select_related('customer', 'sales_order').all().order_by('-invoice_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(invoice_number__icontains=q) |
                Q(customer__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = InvoiceStatus.choices
        ctx['total_receivables'] = sum(inv.balance_due for inv in CustomerInvoice.objects.exclude(status=InvoiceStatus.PAID))
        return ctx

class CustomerInvoiceDetailView(LoginRequiredMixin, DetailView):
    model = CustomerInvoice
    template_name = 'sales/invoice_detail.html'
    context_object_name = 'invoice'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        inv = self.object
        ctx['items'] = inv.items.select_related('product').all()
        ctx['payments'] = inv.payments.all()
        ctx['payment_form'] = PaymentReceivedForm(initial={'amount': inv.balance_due})
        return ctx

class RecordInvoicePaymentView(LoginRequiredMixin, View):
    def post(self, request, pk):
        inv = get_object_or_404(CustomerInvoice, pk=pk)
        form = PaymentReceivedForm(request.POST)
        if form.is_valid():
            payment = SalesWorkflowService.record_payment(
                invoice=inv,
                amount=form.cleaned_data['amount'],
                payment_method=form.cleaned_data['payment_method'],
                reference=form.cleaned_data['transaction_reference'],
                user=request.user,
                notes=form.cleaned_data['notes']
            )
            messages.success(request, f"Payment receipt '{payment.payment_number}' of ${payment.amount:,.2f} recorded.")
        else:
            messages.error(request, "Failed to record payment.")
        return redirect('sales:invoice_detail', pk=pk)
