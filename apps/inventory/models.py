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
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='valuation_layers')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='valuation_layers')
    receipt_date = models.DateTimeField(default=timezone.now, db_index=True)
    quantity_original = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_remaining = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Stock Valuation Layer (FIFO)"
        verbose_name_plural = "Stock Valuation Layers (FIFO)"
        ordering = ['receipt_date']

    def __str__(self):
        return f"{self.product.sku} Layer: {self.quantity_remaining} units @ ${self.unit_cost:.2f}"
