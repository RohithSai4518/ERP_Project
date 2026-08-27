from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, CurrencyConfiguration
from apps.crm.models import Customer, Opportunity
from apps.products.models import Product
from apps.inventory.models import Warehouse

class QuotationStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    SENT = 'sent', 'Sent to Customer'
    ACCEPTED = 'accepted', 'Accepted'
    DECLINED = 'declined', 'Declined'
    CONVERTED = 'converted', 'Converted to Sales Order'
    EXPIRED = 'expired', 'Expired'

class Quotation(TimeStampedModel, SoftDeleteModel):
    """
    Formal sales price quote presented to a client or prospect.
    """
    quotation_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='quotations')
    opportunity = models.ForeignKey(Opportunity, on_delete=models.SET_NULL, null=True, blank=True, related_name='quotations')
    
    quotation_date = models.DateField(default=timezone.now)
    valid_until_date = models.DateField()
    status = models.CharField(max_length=32, choices=QuotationStatus.choices, default=QuotationStatus.DRAFT, db_index=True)
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT)
    payment_terms_days = models.PositiveSmallIntegerField(default=30)
    
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    sales_rep = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_quotations'
    )
    terms_and_conditions = models.TextField(blank=True, default='Payment due within agreed terms. Prices valid for 30 days.')
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Quotation"
        verbose_name_plural = "Quotations"
        ordering = ['-quotation_date', '-created_at']

    def __str__(self):
        return f"{self.quotation_number} - {self.customer.name} (${self.total_amount:,.2f})"

class QuotationItem(TimeStampedModel):
    """
    Line item on sales quotation.
    """
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "Quotation Item"
        verbose_name_plural = "Quotation Items"

    def __str__(self):
        return f"{self.quotation.quotation_number} -> {self.product.sku}: {self.quantity} @ ${self.unit_price:.2f}"

class SOStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    CONFIRMED = 'confirmed', 'Confirmed'
    PROCESSING = 'processing', 'Processing / Picking'
    SHIPPED = 'shipped', 'Shipped / Dispatched'
    DELIVERED = 'delivered', 'Delivered'
    INVOICED = 'invoiced', 'Fully Invoiced'
    CANCELLED = 'cancelled', 'Cancelled'

class SalesOrder(TimeStampedModel, SoftDeleteModel):
    """
    Confirmed customer order authorizing delivery of items and subsequent invoicing.
    """
    so_number = models.CharField(max_length=32, unique=True, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='sales_orders')
    quotation = models.ForeignKey(Quotation, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales_orders')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='sales_orders')
    
    order_date = models.DateField(default=timezone.now)
    expected_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=32, choices=SOStatus.choices, default=SOStatus.DRAFT, db_index=True)
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    sales_rep = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_orders'
    )
    shipping_address = models.TextField(blank=True, default='')
    shipping_carrier = models.CharField(max_length=64, blank=True, default='Standard Freight')
    tracking_number = models.CharField(max_length=64, blank=True, default='')
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Sales Order"
        verbose_name_plural = "Sales Orders"
        ordering = ['-order_date', '-created_at']

    def __str__(self):
        return f"{self.so_number} - {self.customer.name} (${self.total_amount:,.2f}) [{self.get_status_display()}]"

class SalesOrderItem(TimeStampedModel):
    """
    Product line item on confirmed sales order.
    """
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    ordered_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    delivered_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    invoiced_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "Sales Order Item"
        verbose_name_plural = "Sales Order Items"

    def __str__(self):
        return f"{self.sales_order.so_number} -> {self.product.sku}: {self.ordered_quantity} @ ${self.unit_price:.2f}"

class InvoiceStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    ISSUED = 'issued', 'Issued / Sent'
    PARTIALLY_PAID = 'partially_paid', 'Partially Paid'
    PAID = 'paid', 'Fully Paid'
    OVERDUE = 'overdue', 'Overdue'
    CANCELLED = 'cancelled', 'Cancelled'

class CustomerInvoice(TimeStampedModel, SoftDeleteModel):
    """
    Commercial invoice billed to the customer for products sold and delivered.
    """
    invoice_number = models.CharField(max_length=32, unique=True, db_index=True)
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='invoices')
    
    invoice_date = models.DateField(default=timezone.now)
    due_date = models.DateField()
    status = models.CharField(max_length=32, choices=InvoiceStatus.choices, default=InvoiceStatus.ISSUED, db_index=True)
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT)
    payment_terms_days = models.PositiveSmallIntegerField(default=30)
    
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    notes = models.TextField(blank=True, default='Thank you for your business.')

    class Meta:
        verbose_name = "Customer Invoice"
        verbose_name_plural = "Customer Invoices"
        ordering = ['-invoice_date', '-created_at']

    def __str__(self):
        return f"{self.invoice_number} - {self.customer.name} (${self.total_amount:,.2f}) [{self.get_status_display()}]"

    @property
    def balance_due(self) -> Decimal:
        return max(Decimal('0.00'), self.total_amount - self.paid_amount)

    @property
    def is_overdue(self) -> bool:
        return self.status not in (InvoiceStatus.PAID, InvoiceStatus.CANCELLED) and self.due_date < timezone.now().date()

class CustomerInvoiceItem(TimeStampedModel):
    """
    Itemized product line on customer invoice.
    """
    invoice = models.ForeignKey(CustomerInvoice, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_price = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name = "Customer Invoice Item"
        verbose_name_plural = "Customer Invoice Items"

    def __str__(self):
        return f"{self.invoice.invoice_number} -> {self.product.sku}: {self.quantity} x ${self.unit_price:.2f}"

class PaymentReceived(TimeStampedModel):
    """
    Payment receipt recording customer money received against an invoice.
    """
    PAYMENT_METHODS = (
        ('bank_transfer', 'Bank Wire / ACH'),
        ('credit_card', 'Credit Card'),
        ('check', 'Company Check'),
        ('cash', 'Cash'),
        ('other', 'Other Electronic Transfer'),
    )

    payment_number = models.CharField(max_length=32, unique=True, db_index=True)
    invoice = models.ForeignKey(CustomerInvoice, on_delete=models.CASCADE, related_name='payments')
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='payments')
    
    payment_date = models.DateField(default=timezone.now)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_method = models.CharField(max_length=32, choices=PAYMENT_METHODS, default='bank_transfer')
    transaction_reference = models.CharField(max_length=128, blank=True, default='')
    
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_customer_payments'
    )
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Customer Payment Received"
        verbose_name_plural = "Customer Payments Received"
        ordering = ['-payment_date', '-created_at']

    def __str__(self):
        return f"{self.payment_number} - {self.customer.name}: ${self.amount:,.2f} on {self.payment_date}"

# Backward compatibility aliases for serializers and tests
SalesOrderLine = SalesOrderItem
QuotationLine = QuotationItem

