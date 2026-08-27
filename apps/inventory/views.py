from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum, F
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from apps.products.models import Product
from .models import (
    Warehouse, WarehouseLocation, StockLevel, StockMovement,
    StockTransfer, StockTransferItem, StockTransferStatus,
    StockAdjustment, StockAdjustmentItem, StockAdjustmentStatus, MovementType
)
from .forms import WarehouseForm, WarehouseLocationForm, StockTransferForm, StockAdjustmentForm
from .services import InventoryService

class StockLevelListView(LoginRequiredMixin, ListView):
    model = StockLevel
    template_name = 'inventory/stock_list.html'
    context_object_name = 'stock_levels'
    paginate_by = 30

    def get_queryset(self):
        qs = StockLevel.objects.select_related('product', 'warehouse', 'location', 'product__category', 'product__uom').all().order_by('product__name')
        q = self.request.GET.get('q')
        wh = self.request.GET.get('warehouse')
        low_stock = self.request.GET.get('low_stock')

        if q:
            qs = qs.filter(
                Q(product__sku__icontains=q) |
                Q(product__name__icontains=q) |
                Q(warehouse__code__icontains=q)
            )
        if wh:
            qs = qs.filter(warehouse_id=wh)
        if low_stock == '1':
            qs = qs.filter(quantity_on_hand__lte=F('reorder_point'))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['warehouses'] = Warehouse.objects.filter(is_active=True)
        ctx['total_products_stocked'] = StockLevel.objects.values('product').distinct().count()
        ctx['low_stock_count'] = StockLevel.objects.filter(quantity_on_hand__lte=F('reorder_point')).count()
        return ctx

class WarehouseListView(LoginRequiredMixin, ListView):
    model = Warehouse
    template_name = 'inventory/warehouse_list.html'
    context_object_name = 'warehouses'

class WarehouseDetailView(LoginRequiredMixin, DetailView):
    model = Warehouse
    template_name = 'inventory/warehouse_detail.html'
    context_object_name = 'warehouse'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        wh = self.object
        ctx['stock_levels'] = wh.stock_levels.select_related('product', 'location').all()
        ctx['locations'] = wh.locations.all()
        ctx['recent_movements'] = StockMovement.objects.filter(
            Q(source_warehouse=wh) | Q(destination_warehouse=wh)
        ).select_related('product')[:20]
        return ctx

class WarehouseCreateView(LoginRequiredMixin, CreateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = 'inventory/warehouse_form.html'

    def form_valid(self, form):
        wh = form.save(commit=False)
        if not hasattr(wh, 'company') or not wh.company:
            wh.company = OrganizationService.get_default_company()
        wh.save()
        messages.success(self.request, f"Warehouse '{wh.name}' created.")
        return redirect('inventory:warehouse_list')

class StockMovementListView(LoginRequiredMixin, ListView):
    model = StockMovement
    template_name = 'inventory/movement_list.html'
    context_object_name = 'movements'
    paginate_by = 40

    def get_queryset(self):
        qs = StockMovement.objects.select_related('product', 'source_warehouse', 'destination_warehouse', 'performed_by').all().order_by('-created_at')
        m_type = self.request.GET.get('type')
        q = self.request.GET.get('q')

        if m_type:
            qs = qs.filter(movement_type=m_type)
        if q:
            qs = qs.filter(
                Q(movement_code__icontains=q) |
                Q(product__sku__icontains=q) |
                Q(product__name__icontains=q) |
                Q(reference_document__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['movement_types'] = MovementType.choices
        return ctx

class StockTransferListView(LoginRequiredMixin, ListView):
    model = StockTransfer
    template_name = 'inventory/transfer_list.html'
    context_object_name = 'transfers'

    def get_queryset(self):
        return StockTransfer.objects.select_related('source_warehouse', 'destination_warehouse', 'requested_by').all().order_by('-created_at')

class StockTransferCreateView(LoginRequiredMixin, CreateView):
    model = StockTransfer
    form_class = StockTransferForm
    template_name = 'inventory/transfer_form.html'

    def form_valid(self, form):
        transfer = form.save(commit=False)
        transfer.transfer_code = NumberingSequenceService.generate_next_code('stock_transfer', custom_prefix='TRF-')
        transfer.requested_by = self.request.user
        transfer.save()
        messages.success(self.request, f"Transfer order '{transfer.transfer_code}' created.")
        return redirect('inventory:transfer_detail', pk=transfer.pk)

class StockTransferDetailView(LoginRequiredMixin, DetailView):
    model = StockTransfer
    template_name = 'inventory/transfer_detail.html'
    context_object_name = 'transfer'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['items'] = self.object.items.select_related('product').all()
        ctx['products'] = Product.objects.filter(is_stockable=True, status='active')
        return ctx

class ExecuteTransferView(LoginRequiredMixin, View):
    def post(self, request, pk):
        transfer = get_object_or_404(StockTransfer, pk=pk)
        try:
            InventoryService.process_stock_transfer(transfer, request.user)
            messages.success(request, f"Stock transfer '{transfer.transfer_code}' completed successfully.")
        except Exception as e:
            messages.error(request, f"Error processing transfer: {str(e)}")
        return redirect('inventory:transfer_detail', pk=pk)

class StockAdjustmentListView(LoginRequiredMixin, ListView):
    model = StockAdjustment
    template_name = 'inventory/adjustment_list.html'
    context_object_name = 'adjustments'

    def get_queryset(self):
        return StockAdjustment.objects.select_related('warehouse', 'adjusted_by').all().order_by('-created_at')

class StockAdjustmentDetailView(LoginRequiredMixin, DetailView):
    model = StockAdjustment
    template_name = 'inventory/adjustment_detail.html'
    context_object_name = 'adjustment'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['items'] = self.object.items.select_related('product').all()
        return ctx
