from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from apps.products.models import Product
from .models import (
    Supplier, SupplierContact, SupplierCategory,
    PurchaseRequisition, PurchaseOrder, PurchaseOrderItem,
    GoodsReceiptNote, GoodsReceiptItem, SupplierInvoice, POStatus
)
from .forms import SupplierForm, PurchaseRequisitionForm, PurchaseOrderForm
from .services import ProcurementWorkflowService

class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier
    template_name = 'procurement/supplier_list.html'
    context_object_name = 'suppliers'
    paginate_by = 25

    def get_queryset(self):
        qs = Supplier.objects.select_related('category', 'currency').all().order_by('name')
        q = self.request.GET.get('q')
        cat = self.request.GET.get('category')
        if q:
            qs = qs.filter(
                Q(supplier_code__icontains=q) |
                Q(name__icontains=q) |
                Q(email__icontains=q) |
                Q(phone__icontains=q)
            )
        if cat:
            qs = qs.filter(category_id=cat)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = SupplierCategory.objects.all()
        ctx['total_suppliers'] = Supplier.objects.count()
        return ctx

class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier
    template_name = 'procurement/supplier_detail.html'
    context_object_name = 'supplier'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        s = self.object
        ctx['contacts'] = s.contacts.all()
        ctx['purchase_orders'] = s.purchase_orders.all()[:10]
        ctx['invoices'] = s.invoices.all()[:10]
        return ctx

class SupplierCreateView(LoginRequiredMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'procurement/supplier_form.html'

    def form_valid(self, form):
        sup = form.save(commit=False)
        if not sup.supplier_code:
            sup.supplier_code = NumberingSequenceService.generate_next_code('supplier', custom_prefix='SUP-')
        if not hasattr(sup, 'company') or not sup.company:
            sup.company = OrganizationService.get_default_company()
        sup.save()
        messages.success(self.request, f"Supplier '{sup.name}' ({sup.supplier_code}) created.")
        return redirect('procurement:supplier_detail', pk=sup.pk)

class SupplierUpdateView(LoginRequiredMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'procurement/supplier_form.html'

    def form_valid(self, form):
        sup = form.save()
        messages.success(self.request, f"Supplier '{sup.name}' updated.")
        return redirect('procurement:supplier_detail', pk=sup.pk)

class PurchaseOrderListView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = 'procurement/po_list.html'
    context_object_name = 'purchase_orders'
    paginate_by = 25

    def get_queryset(self):
        qs = PurchaseOrder.objects.select_related('supplier', 'destination_warehouse', 'buyer').all().order_by('-order_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(po_number__icontains=q) |
                Q(supplier__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = POStatus.choices
        return ctx

class PurchaseOrderDetailView(LoginRequiredMixin, DetailView):
    model = PurchaseOrder
    template_name = 'procurement/po_detail.html'
    context_object_name = 'po'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        po = self.object
        ctx['items'] = po.items.select_related('product').all()
        ctx['goods_receipts'] = po.goods_receipts.prefetch_related('items').all()
        ctx['invoices'] = po.supplier_invoices.all()
        return ctx

class PurchaseOrderCreateView(LoginRequiredMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'procurement/po_form.html'

    def form_valid(self, form):
        po = form.save(commit=False)
        po.po_number = NumberingSequenceService.generate_next_code('purchase_order', custom_prefix='PO-')
        po.currency = po.supplier.currency
        po.buyer = self.request.user
        po.save()
        messages.success(self.request, f"Purchase Order '{po.po_number}' created.")
        return redirect('procurement:po_detail', pk=po.pk)

class ReceiveGoodsView(LoginRequiredMixin, View):
    """Generates a Goods Receipt Note (GRN) for the purchase order."""
    def post(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        delivery_note = request.POST.get('delivery_note', '')

        received_items = []
        for item in po.items.all():
            qty_str = request.POST.get(f'recv_qty_{item.id}')
            if qty_str:
                qty_recv = Decimal(qty_str)
                if qty_recv > 0:
                    received_items.append({
                        'po_item': item,
                        'quantity_received': qty_recv,
                        'quantity_rejected': Decimal('0.00'),
                    })

        if received_items:
            grn = ProcurementWorkflowService.process_goods_receipt(
                purchase_order=po,
                received_items=received_items,
                delivery_note=delivery_note,
                user=request.user
            )
            messages.success(request, f"Goods Receipt Note '{grn.grn_number}' recorded successfully. Inventory updated.")
        else:
            messages.warning(request, "No items received.")

        return redirect('procurement:po_detail', pk=pk)

class CreateSupplierBillView(LoginRequiredMixin, View):
    """Executes 3-Way Match invoice creation from purchase order and goods receipt."""
    def post(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        inv_num = request.POST.get('invoice_number') or f"INV-SUP-{po.po_number}"

        bill = ProcurementWorkflowService.process_3way_matched_invoice(
            purchase_order=po,
            supplier_invoice_number=inv_num
        )
        messages.success(request, f"Supplier Bill '{bill.system_bill_number}' generated with 3-way match validation. Total: ${bill.total_amount:,.2f}.")
        return redirect('procurement:po_detail', pk=pk)
