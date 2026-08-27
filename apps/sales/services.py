from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.inventory.services import InventoryService
from .models import (
    Quotation, QuotationItem, QuotationStatus,
    SalesOrder, SalesOrderItem, SOStatus,
    CustomerInvoice, CustomerInvoiceItem, InvoiceStatus,
    PaymentReceived
)

class SalesWorkflowService:
    """
    Business logic engine for Order-to-Cash (O2C) lifecycle:
    Quotation -> Sales Order -> Delivery / Fulfillment -> Invoicing -> Payment Collection.
    """

    @classmethod
    @transaction.atomic
    def convert_quotation_to_order(cls, quotation: Quotation, warehouse, user=None) -> SalesOrder:
        """
        Converts an approved quotation into a confirmed sales order.
        """
        so_number = NumberingSequenceService.generate_next_code('sales_order', custom_prefix='SO-')

        sales_order = SalesOrder.objects.create(
            so_number=so_number,
            customer=quotation.customer,
            quotation=quotation,
            warehouse=warehouse,
            currency=quotation.currency,
            subtotal=quotation.subtotal,
            discount_amount=quotation.discount_amount,
            tax_amount=quotation.tax_amount,
            total_amount=quotation.total_amount,
            sales_rep=quotation.sales_rep or user,
            status=SOStatus.CONFIRMED
        )

        for q_item in quotation.items.all():
            SalesOrderItem.objects.create(
                sales_order=sales_order,
                product=q_item.product,
                ordered_quantity=q_item.quantity,
                unit_price=q_item.unit_price,
                discount_percent=q_item.discount_percent,
                tax_percent=q_item.tax_percent,
                tax_amount=q_item.tax_amount,
                total_price=q_item.total_price
            )

        quotation.status = QuotationStatus.CONVERTED
        quotation.save(update_fields=['status', 'updated_at'])

        return sales_order

    @classmethod
    @transaction.atomic
    def fulfill_sales_order(cls, sales_order: SalesOrder, items_to_fulfill: list[dict] = None, user=None) -> SalesOrder:
        """
        Fulfills/delivers sales order items, issuing physical stock from the origin warehouse and consuming FIFO COGS layers.
        """
        all_delivered = True

        for so_item in sales_order.items.all():
            deliver_qty = so_item.ordered_quantity - so_item.delivered_quantity
            if items_to_fulfill:
                matching = next((x for x in items_to_fulfill if x['item_id'] == so_item.id), None)
                if matching:
                    deliver_qty = Decimal(str(matching['quantity']))

            if deliver_qty > Decimal('0.00'):
                # Issue stock from inventory
                if so_item.product.is_stockable:
                    InventoryService.record_issue(
                        product=so_item.product,
                        warehouse=sales_order.warehouse,
                        quantity=deliver_qty,
                        reference_doc=sales_order.so_number,
                        user=user,
                        notes=f"Sales Order Delivery for {sales_order.customer.name}"
                    )

                so_item.delivered_quantity += deliver_qty
                so_item.save(update_fields=['delivered_quantity', 'updated_at'])

            if so_item.delivered_quantity < so_item.ordered_quantity:
                all_delivered = False

        sales_order.status = SOStatus.DELIVERED if all_delivered else SOStatus.SHIPPED
        sales_order.save(update_fields=['status', 'updated_at'])

        return sales_order

    @classmethod
    @transaction.atomic
    def create_invoice_from_order(cls, sales_order: SalesOrder, invoice_date=None, payment_terms_days: int = 30) -> CustomerInvoice:
        """
        Generates a customer invoice for the ordered products.
        """
        inv_date = invoice_date or timezone.now().date()
        due_date = inv_date + timezone.timedelta(days=payment_terms_days)
        inv_number = NumberingSequenceService.generate_next_code('sales_invoice', custom_prefix='INV-')

        invoice = CustomerInvoice.objects.create(
            invoice_number=inv_number,
            sales_order=sales_order,
            customer=sales_order.customer,
            invoice_date=inv_date,
            due_date=due_date,
            currency=sales_order.currency,
            payment_terms_days=payment_terms_days,
            subtotal=sales_order.subtotal,
            tax_amount=sales_order.tax_amount,
            total_amount=sales_order.total_amount,
            status=InvoiceStatus.ISSUED
        )

        for so_item in sales_order.items.all():
            CustomerInvoiceItem.objects.create(
                invoice=invoice,
                product=so_item.product,
                quantity=so_item.ordered_quantity,
                unit_price=so_item.unit_price,
                discount_percent=so_item.discount_percent,
                tax_amount=so_item.tax_amount,
                total_price=so_item.total_price
            )
            so_item.invoiced_quantity = so_item.ordered_quantity
            so_item.save(update_fields=['invoiced_quantity', 'updated_at'])

        sales_order.status = SOStatus.INVOICED
        sales_order.save(update_fields=['status', 'updated_at'])

        return invoice

    @classmethod
    @transaction.atomic
    def record_payment(cls, invoice: CustomerInvoice, amount: Decimal, payment_method: str = 'bank_transfer', reference: str = '', user=None, notes: str = '') -> PaymentReceived:
        """
        Records a customer payment receipt, updates invoice balance and status.
        """
        if amount <= Decimal('0.00'):
            raise ValueError("Payment amount must be positive.")

        payment_number = NumberingSequenceService.generate_next_code('customer_payment', custom_prefix='RCPT-')

        payment = PaymentReceived.objects.create(
            payment_number=payment_number,
            invoice=invoice,
            customer=invoice.customer,
            payment_date=timezone.now().date(),
            amount=amount,
            payment_method=payment_method,
            transaction_reference=reference,
            recorded_by=user,
            notes=notes
        )

        invoice.paid_amount += amount
        if invoice.paid_amount >= invoice.total_amount:
            invoice.status = InvoiceStatus.PAID
        else:
            invoice.status = InvoiceStatus.PARTIALLY_PAID
        invoice.save(update_fields=['paid_amount', 'status', 'updated_at'])

        return payment
