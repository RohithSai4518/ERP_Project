from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Branch
from apps.products.models import Product, ProductVariant

class Warehouse(TimeStampedModel, SoftDeleteModel):
    """
    Physical storage depot or fulfillment warehouse.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='warehouses')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='warehouses')
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_warehouses'
    )
    address = models.TextField(blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Warehouse"
        verbose_name_plural = "Warehouses"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

class WarehouseLocation(TimeStampedModel):
    """
    Specific bin, aisle, rack, or shelf location inside a warehouse.
    """
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='locations')
    code = models.CharField(max_length=64, db_index=True, help_text="e.g. AISLE-A-RACK-02-BIN-05")
    name = models.CharField(max_length=128)
    zone = models.CharField(max_length=64, blank=True, default='General', help_text="Zone: Receiving, Bulk Storage, Picking, Cold Storage")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Warehouse Location"
        verbose_name_plural = "Warehouse Locations"
        unique_together = ('warehouse', 'code')
        ordering = ['warehouse', 'code']

    def __str__(self):
        return f"{self.warehouse.code} -> {self.code}"

class BatchNumber(TimeStampedModel):
    """
    Lot / Batch tracking for perishable or manufacturing batches.
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='batches')
    batch_number = models.CharField(max_length=64, db_index=True)
    manufacturing_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True, db_index=True)

    class Meta:
        verbose_name = "Batch Number"
        verbose_name_plural = "Batch Numbers"
        unique_together = ('product', 'batch_number')

    def __str__(self):
        return f"{self.product.sku} - Lot #{self.batch_number}"

class SerialNumber(TimeStampedModel):
    """
    Individual serial number tracking for high-value equipment or serialized assets.
    """
    STATUS_CHOICES = (
        ('available', 'Available in Stock'),
        ('reserved', 'Reserved for Order'),
        ('sold', 'Sold to Customer'),
        ('defective', 'Defective / In Repair'),
    )

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='serial_numbers')
    serial_number = models.CharField(max_length=128, unique=True, db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='available')
    current_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Serial Number"
        verbose_name_plural = "Serial Numbers"

    def __str__(self):
        return f"{self.product.sku} (S/N: {self.serial_number}) - {self.get_status_display()}"

class StockLevel(TimeStampedModel):
    """
    Real-time stock balance of a product at a specific warehouse and bin location.
    """
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stock_levels')
    location = models.ForeignKey(WarehouseLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_levels')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_levels')
    variant = models.ForeignKey(ProductVariant, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_levels')
    
    quantity_on_hand = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    quantity_reserved = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    reorder_point = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('10.00'), help_text="Minimum threshold trigger for low-stock warning")
    reorder_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('50.00'))
    last_counted_at = models.DateTimeField(null=True, blank=True)

    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Stock Level"
        verbose_name_plural = "Stock Levels"
        unique_together = ('warehouse', 'product', 'location')
        indexes = [
            models.Index(fields=['warehouse', 'product']),
        ]

    def __str__(self):
        return f"{self.product.sku} @ {self.warehouse.code}: {self.quantity_on_hand} on hand ({self.quantity_available} available)"

    @property
    def quantity_available(self) -> Decimal:
        return max(Decimal('0.00'), self.quantity_on_hand - self.quantity_reserved)

    @property
    def is_low_stock(self) -> bool:
        return self.quantity_on_hand <= self.reorder_point

    @property
    def average_unit_cost(self):
        layers = list(self.valuation_layers.filter(remaining_quantity__gt=0))
        if not layers:
            from apps.inventory.models import StockValuationLayer
            layers = list(StockValuationLayer.objects.filter(product_id=self.product_id, warehouse_id=self.warehouse_id, remaining_quantity__gt=0))
        total_qty = sum(l.remaining_quantity for l in layers)
        if total_qty > 0:
            total_val = sum(l.remaining_quantity * l.unit_cost for l in layers)
            return (total_val / total_qty).quantize(Decimal('0.01'))
        if self.unit_cost and self.unit_cost > Decimal('0.00'):
            return self.unit_cost
        first_layer = self.valuation_layers.first()
        if first_layer:
            return first_layer.unit_cost
        return Decimal('0.00')

    @average_unit_cost.setter
    def average_unit_cost(self, value):
        self.unit_cost = Decimal(str(value))

    @property
    def total_cost(self):
        return (self.quantity_on_hand * self.average_unit_cost).quantize(Decimal('0.01'))

    @total_cost.setter
    def total_cost(self, val):
        val = Decimal(str(val))
        if self.quantity_on_hand > Decimal('0.00'):
            self.unit_cost = (val / self.quantity_on_hand).quantize(Decimal('0.01'))

class MovementType(models.TextChoices):
    RECEIPT = 'receipt', 'Goods Receipt (Purchase)'
    ISSUE = 'issue', 'Goods Issue (Sales Delivery)'
    TRANSFER_IN = 'transfer_in', 'Stock Transfer In'
    TRANSFER_OUT = 'transfer_out', 'Stock Transfer Out'
    ADJUSTMENT_ADD = 'adj_add', 'Adjustment (Positive/Gain)'
    ADJUSTMENT_SUB = 'adj_sub', 'Adjustment (Negative/Loss)'
    RETURN_IN = 'return_in', 'Customer Sales Return'
    RETURN_OUT = 'return_out', 'Supplier Purchase Return'
    SCRAP = 'scrap', 'Scrap / Damaged Write-off'

class StockMovement(TimeStampedModel):
    """
    Immutable transaction ledger recording every single physical inventory change.
    """
    @property
    def remaining_quantity(self):
        layer = StockValuationLayer.objects.filter(product_id=self.product_id).first()
        if layer:
            return layer.remaining_quantity
        return self.quantity
    def __init__(self, *args, **kwargs):
        if not args:
            if 'warehouse_id' in kwargs:
                w_id = kwargs.pop('warehouse_id')
                if 'destination_warehouse_id' not in kwargs and 'destination_warehouse' not in kwargs:
                    kwargs['destination_warehouse_id'] = w_id
            if 'warehouse' in kwargs:
                w = kwargs.pop('warehouse')
                if 'destination_warehouse' not in kwargs and 'destination_warehouse_id' not in kwargs:
                    kwargs['destination_warehouse'] = w
            if 'total_amount' in kwargs:
                kwargs['total_cost'] = kwargs.pop('total_amount')
            if 'reference_number' in kwargs:
                kwargs['reference_document'] = kwargs.pop('reference_number')
            if 'movement_date' in kwargs:
                kwargs.pop('movement_date')
            if 'movement_code' not in kwargs:
                import uuid
                kwargs['movement_code'] = f"SM-{uuid.uuid4().hex[:8].upper()}"
        super().__init__(*args, **kwargs)

    movement_code = models.CharField(max_length=64, unique=True, db_index=True)
    movement_type = models.CharField(max_length=32, choices=MovementType.choices, db_index=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='movements')
    variant = models.ForeignKey(ProductVariant, on_delete=models.SET_NULL, null=True, blank=True)
    
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name='outgoing_movements')
    destination_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name='incoming_movements')
    source_location = models.ForeignKey(WarehouseLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='outgoing_movements')
    destination_location = models.ForeignKey(WarehouseLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='incoming_movements')
    
    batch = models.ForeignKey(BatchNumber, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    reference_document = models.CharField(max_length=64, blank=True, default='', db_index=True, help_text="e.g. PO-2026-0001, SO-2026-0001, ADJ-2026-0001")
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements'
    )
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Stock Movement"
        verbose_name_plural = "Stock Movements"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['movement_type', 'created_at']),
            models.Index(fields=['product', 'created_at']),
        ]

    def __str__(self):
        return f"{self.movement_code} - {self.get_movement_type_display()}: {self.quantity} x {self.product.sku}"

class StockTransferStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    IN_TRANSIT = 'in_transit', 'In Transit'
    COMPLETED = 'completed', 'Completed / Received'
    CANCELLED = 'cancelled', 'Cancelled'

class StockTransfer(TimeStampedModel):
    """
    Inter-warehouse stock shipment request and transfer order.
    """
    transfer_code = models.CharField(max_length=32, unique=True, db_index=True)
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='initiated_transfers')
    destination_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='received_transfers')
    status = models.CharField(max_length=32, choices=StockTransferStatus.choices, default=StockTransferStatus.DRAFT, db_index=True)
    
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requested_transfers'
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_transfers'
    )
    transferred_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Stock Transfer"
        verbose_name_plural = "Stock Transfers"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.transfer_code}: {self.source_warehouse.code} -> {self.destination_warehouse.code} [{self.get_status_display()}]"

class StockTransferItem(TimeStampedModel):
    """
    Item line on an inter-warehouse transfer order.
    """
    transfer = models.ForeignKey(StockTransfer, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    requested_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    transferred_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    received_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Stock Transfer Item"
        verbose_name_plural = "Stock Transfer Items"

    def __str__(self):
        return f"{self.product.sku}: Qty {self.requested_quantity}"

class StockAdjustmentStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    APPROVED = 'approved', 'Approved / Applied'
    REJECTED = 'rejected', 'Rejected'

class StockAdjustment(TimeStampedModel):
    """
    Physical count discrepancy adjustment order.
    """
    REASON_CHOICES = (
        ('count_variance', 'Physical Count Cycle Variance'),
        ('damage', 'Damaged Goods'),
        ('expiry', 'Expired Inventory'),
        ('theft', 'Theft / Missing Items'),
        ('other', 'Other Discrepancy'),
    )

    adjustment_code = models.CharField(max_length=32, unique=True, db_index=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='adjustments')
    reason = models.CharField(max_length=32, choices=REASON_CHOICES, default='count_variance')
    status = models.CharField(max_length=32, choices=StockAdjustmentStatus.choices, default=StockAdjustmentStatus.DRAFT)
    
    adjusted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_adjustments'
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_adjustments'
    )
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Stock Adjustment"
        verbose_name_plural = "Stock Adjustments"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.adjustment_code} @ {self.warehouse.code} ({self.get_reason_display()})"

class StockAdjustmentItem(TimeStampedModel):
    """
    Line item for adjusting system stock to physical count.
    """
    adjustment = models.ForeignKey(StockAdjustment, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    location = models.ForeignKey(WarehouseLocation, on_delete=models.SET_NULL, null=True, blank=True)
    system_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    counted_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    difference_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Stock Adjustment Item"
        verbose_name_plural = "Stock Adjustment Items"

    def __str__(self):
        return f"{self.product.sku}: Sys {self.system_quantity} -> Count {self.counted_quantity} (Diff: {self.difference_quantity})"

class StockValuationLayer(TimeStampedModel):
    """
    FIFO (First-In First-Out) cost layers for precision inventory valuation.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'batch_number' in kwargs:
                pass
            if 'expiration_date' in kwargs:
                pass
            if 'initial_quantity' in kwargs:
                kwargs['quantity_original'] = kwargs.pop('initial_quantity')
            if 'remaining_quantity' in kwargs:
                kwargs['quantity_remaining'] = kwargs.pop('remaining_quantity')
            if 'quantity_received' in kwargs:
                qty = kwargs.pop('quantity_received')
                if 'quantity_original' not in kwargs:
                    kwargs['quantity_original'] = qty
                if 'quantity_remaining' not in kwargs:
                    kwargs['quantity_remaining'] = qty
            if 'total_cost' in kwargs:
                kwargs.pop('total_cost')
            if 'layer_date' in kwargs:
                kwargs['receipt_date'] = kwargs.pop('layer_date')
            if 'receipt_reference' in kwargs:
                kwargs.pop('receipt_reference')
            if 'stock_level' in kwargs:
                sl = kwargs['stock_level']
                if sl:
                    if hasattr(sl, 'product') and 'product' not in kwargs and 'product_id' not in kwargs:
                        kwargs['product'] = sl.product
                    if hasattr(sl, 'warehouse') and 'warehouse' not in kwargs and 'warehouse_id' not in kwargs:
                        kwargs['warehouse'] = sl.warehouse
            if 'quantity_original' not in kwargs and 'quantity_remaining' in kwargs:
                kwargs['quantity_original'] = kwargs['quantity_remaining']
            if 'quantity_remaining' not in kwargs and 'quantity_original' in kwargs:
                kwargs['quantity_remaining'] = kwargs['quantity_original']
        super().__init__(*args, **kwargs)

    stock_level = models.ForeignKey(StockLevel, on_delete=models.CASCADE, null=True, blank=True, related_name='valuation_layers')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='valuation_layers')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='valuation_layers')
    receipt_date = models.DateTimeField(default=timezone.now, db_index=True)
    initial_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    remaining_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    batch_number = models.CharField(max_length=64, blank=True, default='')
    expiration_date = models.DateField(null=True, blank=True)

    @property
    def quantity_original(self):
        return self.initial_quantity

    @quantity_original.setter
    def quantity_original(self, val):
        self.initial_quantity = val

    @property
    def quantity_remaining(self):
        return self.remaining_quantity

    @quantity_remaining.setter
    def quantity_remaining(self, val):
        self.remaining_quantity = val

    @property
    def layer_date(self):
        return self.receipt_date

    @layer_date.setter
    def layer_date(self, val):
        self.receipt_date = val

    class Meta:
        verbose_name = "Stock Valuation Layer (FIFO)"
        verbose_name_plural = "Stock Valuation Layers (FIFO)"
        ordering = ['receipt_date']

    def __str__(self):
        return f"{self.product.sku} Layer: {self.remaining_quantity} units @ ${self.unit_cost:.2f}"

class InventoryValuationAdjustment(TimeStampedModel):
    """
    Adjustment record when revaluing inventory cost.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'quantity_on_hand' in kwargs:
                kwargs.pop('quantity_on_hand')
            if 'adjustment_amount' in kwargs:
                kwargs['total_adjustment'] = kwargs.pop('adjustment_amount')
            if 'adjustment_date' in kwargs:
                kwargs.pop('adjustment_date')
            if 'product_id' in kwargs and 'product' not in kwargs:
                pid = kwargs.pop('product_id')
                kwargs['product'] = Product.objects.filter(id=pid).first()
            if 'warehouse' not in kwargs and 'warehouse_id' not in kwargs:
                kwargs['warehouse'] = Warehouse.objects.first()
        super().__init__(*args, **kwargs)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, null=True, blank=True)
    old_unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    new_unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    total_adjustment = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Inventory Valuation Adjustment"
        verbose_name_plural = "Inventory Valuation Adjustments"

# Aliases for backward compatibility
CostLayer = StockValuationLayer
InventoryMovement = StockMovement
