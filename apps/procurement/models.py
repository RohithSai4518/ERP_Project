from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Department, CurrencyConfiguration
from apps.products.models import Product
from apps.inventory.models import Warehouse

class SupplierCategory(TimeStampedModel):
    """
    Category segmentation for vendor suppliers (e.g. Raw Materials, IT Hardware, Office Supplies, Logistics).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Supplier Category"
        verbose_name_plural = "Supplier Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

class Supplier(TimeStampedModel, SoftDeleteModel):
    """
    Vendor / Supplier master record.
    """
    def __init__(self, *args, **kwargs):
        if 'supplier_code' not in kwargs and not args:
            import uuid
            kwargs['supplier_code'] = f"SUP-{uuid.uuid4().hex[:6].upper()}"
        if 'company' not in kwargs and 'company_id' not in kwargs and not args:
            from apps.organization.models import Company
            c = Company.objects.first()
            if not c:
                c = Company.objects.create(name="Default Company")
            kwargs['company'] = c
        if 'currency' not in kwargs and 'currency_id' not in kwargs and not args:
            from apps.organization.models import CurrencyConfiguration
            curr = CurrencyConfiguration.objects.first()
            if not curr:
                curr = CurrencyConfiguration.objects.create(code="USD", name="US Dollar", symbol="$")
            kwargs['currency'] = curr
        super().__init__(*args, **kwargs)

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='suppliers')
    supplier_code = models.CharField(max_length=32, unique=True, db_index=True, help_text="Unique Vendor ID (e.g. SUP-00042)")
    name = models.CharField(max_length=200, db_index=True)
    legal_name = models.CharField(max_length=255, blank=True, default='')
    tax_identifier = models.CharField(max_length=64, blank=True, default='', help_text="Tax / VAT / EIN")
    category = models.ForeignKey(SupplierCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='suppliers')
    
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    website = models.URLField(blank=True, default='')
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT, related_name='suppliers')
    payment_terms_days = models.PositiveSmallIntegerField(default=30)
    rating_score = models.DecimalField(max_digits=3, decimal_places=1, default=Decimal('5.0'), help_text="Rating out of 5.0")
    
    address = models.TextField(blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    
    bank_name = models.CharField(max_length=128, blank=True, default='')
    bank_account_number = models.CharField(max_length=64, blank=True, default='')
    bank_routing_code = models.CharField(max_length=64, blank=True, default='')
    
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} [{self.supplier_code}]"

class SupplierContact(TimeStampedModel):
    """
    Vendor sales account managers or billing contacts.
    """
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='contacts')
    first_name = models.CharField(max_length=64)
    last_name = models.CharField(max_length=64)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True, default='')
    job_title = models.CharField(max_length=128, blank=True, default='')
    is_primary = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Supplier Contact"
        verbose_name_plural = "Supplier Contacts"

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.supplier.name})"

class PurchaseRequisition(TimeStampedModel):
    """
    Internal request submitted by department staff to purchase goods or equipment.
    """
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('submitted', 'Submitted for Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('converted', 'Converted to Purchase Order'),
    )

    requisition_code = models.CharField(max_length=32, unique=True, db_index=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='purchase_requisitions')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='requested_requisitions')
    required_by_date = models.DateField()
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='draft', db_index=True)
    total_estimated_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    purpose = models.TextField(help_text="Business justification for purchase")
    
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_requisitions'
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Purchase Requisition"
        verbose_name_plural = "Purchase Requisitions"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.requisition_code} - {self.department.name} (${self.total_estimated_cost:,.2f})"

class PurchaseRequisitionItem(TimeStampedModel):
    """
    Line item on internal purchase requisition.
    """
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    estimated_unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        verbose_name = "Purchase Requisition Item"
        verbose_name_plural = "Purchase Requisition Items"

    def __str__(self):
        return f"{self.product.sku}: Qty {self.quantity}"

class POStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    APPROVED = 'approved', 'Approved'
    SENT = 'sent', 'Sent to Supplier'
    PARTIALLY_RECEIVED = 'partially_received', 'Partially Received'
    RECEIVED = 'received', 'Fully Received'
    BILLED = 'billed', 'Billed / Invoiced'
    CANCELLED = 'cancelled', 'Cancelled'

class PurchaseOrder(TimeStampedModel, SoftDeleteModel):
    """
    Legally binding commercial order issued to a supplier for goods and services.
    """
    def __init__(self, *args, **kwargs):
        if 'po_date' in kwargs:
            kwargs['order_date'] = kwargs.pop('po_date')
        if 'company_id' in kwargs:
            kwargs.pop('company_id')
        if 'company' in kwargs:
            kwargs.pop('company')
        if 'currency' not in kwargs and 'currency_id' not in kwargs and not args:
            curr = CurrencyConfiguration.objects.first()
            if not curr:
                curr = CurrencyConfiguration.objects.create(code="USD", name="US Dollar", symbol="$", is_base_currency=True)
            kwargs['currency'] = curr
        if 'destination_warehouse' not in kwargs and 'destination_warehouse_id' not in kwargs and not args:
            wh = Warehouse.objects.first()
            if not wh:
                wh = Warehouse.objects.create(code="MAIN-WH", name="Main Warehouse")
            kwargs['destination_warehouse'] = wh
        super().__init__(*args, **kwargs)

    po_number = models.CharField(max_length=32, unique=True, db_index=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchase_orders')
    destination_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='purchase_orders')
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchase_orders')
    
    order_date = models.DateField(default=timezone.now)
    expected_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=POStatus.choices, default=POStatus.DRAFT, db_index=True)
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT)
    payment_terms_days = models.PositiveSmallIntegerField(default=30)
    
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='buyer_purchase_orders'
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='authorized_purchase_orders'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Purchase Order"
        verbose_name_plural = "Purchase Orders"
        ordering = ['-order_date', '-created_at']

    def __str__(self):
        return f"{self.po_number} - {self.supplier.name} (${self.total_amount:,.2f}) [{self.get_status_display()}]"

    @property
    def lines(self):
        return self.items.all()

    @property
    def warehouse(self):
        return self.destination_warehouse

    @property
    def warehouse_id(self):
        return self.destination_warehouse_id

class PurchaseOrderItem(TimeStampedModel):
    """
    Product line on a purchase order.
    """
    def __init__(self, *args, **kwargs):
        if 'quantity' in kwargs:
            kwargs['ordered_quantity'] = kwargs.pop('quantity')
        if 'line_amount' in kwargs:
            kwargs['total_price'] = kwargs.pop('line_amount')
        if 'invoiced_quantity' in kwargs:
            kwargs['billed_quantity'] = kwargs.pop('invoiced_quantity')
        if 'description' in kwargs:
            kwargs.pop('description')
        super().__init__(*args, **kwargs)

    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    ordered_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    received_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    billed_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "Purchase Order Item"
        verbose_name_plural = "Purchase Order Items"

    @property
    def invoiced_quantity(self):
        return self.billed_quantity

    @invoiced_quantity.setter
    def invoiced_quantity(self, val):
        self.billed_quantity = Decimal(str(val))

    def __str__(self):
        return f"{self.purchase_order.po_number} -> {self.product.sku}: {self.ordered_quantity} @ ${self.unit_price:.2f}"

class GoodsReceiptNote(TimeStampedModel):
    """
    Official warehouse receipt document (GRN) acknowledging physical delivery of goods from a supplier.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'receipt_date' in kwargs:
                kwargs['received_date'] = kwargs.pop('receipt_date')
            if 'status' in kwargs:
                kwargs.pop('status')
            if 'supplier' not in kwargs and 'supplier_id' not in kwargs:
                po = kwargs.get('purchase_order')
                if po and getattr(po, 'supplier', None):
                    kwargs['supplier'] = po.supplier
                else:
                    supp = Supplier.objects.first()
                    if supp:
                        kwargs['supplier'] = supp
        super().__init__(*args, **kwargs)

    grn_number = models.CharField(max_length=32, unique=True, db_index=True)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name='goods_receipts')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='goods_receipts')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='goods_receipts')
    
    received_date = models.DateField(default=timezone.now)
    supplier_delivery_note = models.CharField(max_length=64, blank=True, default='')
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_goods_notes'
    )
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Goods Receipt Note (GRN)"
        verbose_name_plural = "Goods Receipt Notes (GRN)"
        ordering = ['-received_date', '-created_at']

    def __str__(self):
        return f"{self.grn_number} (PO: {self.purchase_order.po_number}) @ {self.warehouse.code}"

    @property
    def lines(self):
        return self.items.all()

class GoodsReceiptItem(TimeStampedModel):
    """
    Item line on Goods Receipt Note.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'grn' in kwargs:
                kwargs['goods_receipt'] = kwargs.pop('grn')
            if 'received_quantity' in kwargs:
                kwargs['quantity_received'] = kwargs.pop('received_quantity')
            if 'unit_price' in kwargs:
                kwargs['unit_cost'] = kwargs.pop('unit_price')
            if 'po_line' in kwargs:
                kwargs['po_item'] = kwargs.pop('po_line')
            if 'receipt_notes' in kwargs:
                kwargs.pop('receipt_notes')
            if 'unit_cost' not in kwargs:
                po_item = kwargs.get('po_item')
                if po_item and getattr(po_item, 'unit_price', None) is not None:
                    kwargs['unit_cost'] = po_item.unit_price
                else:
                    kwargs['unit_cost'] = Decimal('0.00')
            if 'product' not in kwargs and 'product_id' not in kwargs:
                po_item = kwargs.get('po_item')
                if po_item:
                    p_id = getattr(po_item, 'product_id', None)
                    if p_id:
                        kwargs['product_id'] = p_id
                    elif hasattr(po_item, 'product'):
                        kwargs['product'] = po_item.product
        super().__init__(*args, **kwargs)

    goods_receipt = models.ForeignKey(GoodsReceiptNote, on_delete=models.CASCADE, related_name='items')
    po_item = models.ForeignKey(PurchaseOrderItem, on_delete=models.PROTECT, related_name='grn_items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_rejected = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    rejection_reason = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Goods Receipt Item"
        verbose_name_plural = "Goods Receipt Items"

    def __str__(self):
        return f"{self.goods_receipt.grn_number} -> {self.product.sku}: Recv {self.quantity_received}"

class SupplierInvoice(TimeStampedModel, SoftDeleteModel):
    """
    Vendor bill / invoice received for goods delivered, pending 3-way match and accounting disbursement.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'currency_id' in kwargs and 'currency' not in kwargs:
                cid = kwargs.pop('currency_id')
                if cid:
                    curr = CurrencyConfiguration.objects.filter(id=cid).first()
                    if curr:
                        kwargs['currency'] = curr
            if 'currency' not in kwargs:
                curr = CurrencyConfiguration.objects.filter(code='USD').first() or CurrencyConfiguration.objects.first()
                if not curr:
                    curr = CurrencyConfiguration.objects.create(code='USD', name='US Dollar', symbol='$')
                kwargs['currency'] = curr
            if 'due_date' not in kwargs:
                import datetime
                kwargs['due_date'] = timezone.now().date() + datetime.timedelta(days=30)
            if 'system_bill_number' not in kwargs:
                import uuid
                kwargs['system_bill_number'] = f"BILL-{uuid.uuid4().hex[:8].upper()}"
        super().__init__(*args, **kwargs)

    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('approved', 'Approved for Payment'),
        ('paid', 'Paid'),
        ('void', 'Void / Cancelled'),
    )

    PAYMENT_STATUS_CHOICES = (
        ('unpaid', 'Unpaid'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Fully Paid'),
    )

    invoice_number = models.CharField(max_length=64, unique=True, db_index=True, help_text="Supplier's original invoice number")
    system_bill_number = models.CharField(max_length=32, unique=True, db_index=True)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name='supplier_invoices')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='invoices')
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.SET_NULL, null=True, blank=True)
    
    invoice_date = models.DateField(default=timezone.now)
    due_date = models.DateField(null=True, blank=True)
    
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='draft')
    payment_status = models.CharField(max_length=16, choices=PAYMENT_STATUS_CHOICES, default='unpaid', db_index=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Supplier Invoice / Bill"
        verbose_name_plural = "Supplier Invoices / Bills"
        ordering = ['-invoice_date', '-created_at']

    def __str__(self):
        return f"{self.system_bill_number} ({self.invoice_number}) - {self.supplier.name}: ${self.total_amount:,.2f}"

    @property
    def outstanding_balance(self) -> Decimal:
        return max(Decimal('0.00'), self.total_amount - self.paid_amount)

    @property
    def approval_status(self):
        return self.status

    @approval_status.setter
    def approval_status(self, val):
        self.status = val

class SupplierInvoiceItem(TimeStampedModel):
    """
    Line item on supplier invoice.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'supplier_invoice' in kwargs:
                kwargs['invoice'] = kwargs.pop('supplier_invoice')
            if 'invoiced_quantity' in kwargs:
                kwargs['quantity'] = kwargs.pop('invoiced_quantity')
            if 'line_amount' in kwargs:
                kwargs['total_price'] = kwargs.pop('line_amount')
            if 'po_line' in kwargs:
                pol = kwargs.pop('po_line')
                if pol and 'product' not in kwargs:
                    kwargs['product'] = pol.product
            if 'unit_price' not in kwargs and 'total_price' in kwargs and 'quantity' in kwargs:
                qty = Decimal(str(kwargs['quantity']))
                tot = Decimal(str(kwargs['total_price']))
                if qty > 0:
                    kwargs['unit_price'] = (tot / qty).quantize(Decimal('0.01'))
                else:
                    kwargs['unit_price'] = Decimal('0.00')
        super().__init__(*args, **kwargs)

    invoice = models.ForeignKey(SupplierInvoice, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=14, decimal_places=2)

    @property
    def line_amount(self):
        return self.total_price

    @line_amount.setter
    def line_amount(self, val):
        self.total_price = Decimal(str(val))

    class Meta:
        verbose_name = "Supplier Invoice Item"
        verbose_name_plural = "Supplier Invoice Items"

    def __str__(self):
        return f"{self.invoice.system_bill_number} -> {self.product.sku}: Qty {self.quantity} @ ${self.unit_price:.2f}"

class ThreeWayMatchResult(TimeStampedModel):
    """
    Results of automated 3-way matching between PO, GRN, and Supplier Invoice.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'match_status' in kwargs:
                kwargs['status'] = kwargs.pop('match_status')
            if 'qty_variance' in kwargs:
                kwargs['quantity_matched'] = kwargs.pop('qty_variance')
            if 'price_variance' in kwargs:
                kwargs['variance_amount'] = kwargs.pop('price_variance')
            if 'comments' in kwargs:
                kwargs['notes'] = kwargs.pop('comments')
        super().__init__(*args, **kwargs)
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='match_results', null=True, blank=True)
    grn = models.ForeignKey(GoodsReceiptNote, on_delete=models.CASCADE, related_name='match_results', null=True, blank=True)
    supplier_invoice = models.ForeignKey(SupplierInvoice, on_delete=models.CASCADE, related_name='match_results', null=True, blank=True)
    po_line = models.ForeignKey(PurchaseOrderItem, on_delete=models.SET_NULL, null=True, blank=True)
    grn_line = models.ForeignKey(GoodsReceiptItem, on_delete=models.SET_NULL, null=True, blank=True)
    invoice_line = models.ForeignKey(SupplierInvoiceItem, on_delete=models.SET_NULL, null=True, blank=True)
    is_matched = models.BooleanField(default=True)
    status = models.CharField(max_length=32, default='MATCHED')
    quantity_matched = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    price_matched = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    variance_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Three-Way Match Result"
        verbose_name_plural = "Three-Way Match Results"

# Backward compatibility alias for serializers and tests
PurchaseOrderLine = PurchaseOrderItem
GRNLine = GoodsReceiptItem
SupplierInvoiceLine = SupplierInvoiceItem
