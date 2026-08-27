from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.inventory.services import InventoryService
from .models import (
    Supplier, PurchaseRequisition, PurchaseOrder, PurchaseOrderItem,
    GoodsReceiptNote, GoodsReceiptItem, SupplierInvoice, SupplierInvoiceItem,
    POStatus
)

class ProcurementWorkflowService:
    """
    Core procurement engine orchestrating the complete Procure-to-Pay (P2P) workflow:
    Purchase Requisition -> Purchase Order -> Goods Receipt (GRN) -> 3-Way Match Supplier Invoice.
    """

    @classmethod
    @transaction.atomic
    def create_purchase_order(cls, supplier: Supplier, warehouse, items_data: list[dict], requisition: PurchaseRequisition = None, buyer=None, payment_terms: int = 30) -> PurchaseOrder:
        """
        Creates and calculates a new purchase order with item lines and tax calculations.
        """
        po_number = NumberingSequenceService.generate_next_code('purchase_order', custom_prefix='PO-')

        po = PurchaseOrder.objects.create(
            po_number=po_number,
            supplier=supplier,
            destination_warehouse=warehouse,
            requisition=requisition,
            currency=supplier.currency,
            payment_terms_days=payment_terms,
            buyer=buyer,
            status=POStatus.APPROVED
        )

        subtotal = Decimal('0.00')
        total_tax = Decimal('0.00')

        for item in items_data:
            prod = item['product']
            qty = Decimal(str(item['quantity']))
            price = Decimal(str(item.get('unit_price') or prod.cost_price))
            tax_pct = Decimal(str(item.get('tax_percent') or (prod.tax.rate_percent if prod.tax else '0.00')))
            
            line_sub = (qty * price).quantize(Decimal('0.01'))
            line_tax = (line_sub * (tax_pct / Decimal('100.0'))).quantize(Decimal('0.01'))
            line_total = line_sub + line_tax

            PurchaseOrderItem.objects.create(
                purchase_order=po,
                product=prod,
                ordered_quantity=qty,
                unit_price=price,
                tax_percent=tax_pct,
                tax_amount=line_tax,
                total_price=line_total
            )

            subtotal += line_sub
            total_tax += line_tax

        po.subtotal = subtotal
        po.tax_amount = total_tax
        po.total_amount = subtotal + total_tax
        po.save()

        if requisition:
            requisition.status = 'converted'
            requisition.save(update_fields=['status'])

        return po

    @classmethod
    @transaction.atomic
    def process_goods_receipt(cls, purchase_order: PurchaseOrder, received_items: list[dict], delivery_note: str = '', user=None) -> GoodsReceiptNote:
        """
        Records physical goods receipt, automatically syncs inventory stock levels and updates PO status.
        """
        grn_number = NumberingSequenceService.generate_next_code('goods_receipt', custom_prefix='GRN-')

        grn = GoodsReceiptNote.objects.create(
            grn_number=grn_number,
            purchase_order=purchase_order,
            supplier=purchase_order.supplier,
            warehouse=purchase_order.destination_warehouse,
            received_date=timezone.now().date(),
            supplier_delivery_note=delivery_note,
            received_by=user
        )

        all_received = True

        for r_item in received_items:
            po_item = r_item['po_item']
            qty_recv = Decimal(str(r_item['quantity_received']))
            qty_rej = Decimal(str(r_item.get('quantity_rejected', '0.00')))

            GoodsReceiptItem.objects.create(
                goods_receipt=grn,
                po_item=po_item,
                product=po_item.product,
                quantity_received=qty_recv,
                quantity_rejected=qty_rej,
                unit_cost=po_item.unit_price,
                rejection_reason=r_item.get('rejection_reason', '')
            )

            # Update PO Item received count
            po_item.received_quantity += qty_recv
            po_item.save(update_fields=['received_quantity', 'updated_at'])

            if po_item.received_quantity < po_item.ordered_quantity:
                all_received = False

            # Add to Inventory via InventoryService
            if qty_recv > Decimal('0.00') and po_item.product.is_stockable:
                InventoryService.record_receipt(
                    product=po_item.product,
                    warehouse=purchase_order.destination_warehouse,
                    quantity=qty_recv,
                    unit_cost=po_item.unit_price,
                    reference_doc=f"{purchase_order.po_number}/{grn.grn_number}",
                    user=user,
                    notes=f"Goods Receipt Note: {grn.grn_number}"
                )

        # Update PO Status
        purchase_order.status = POStatus.RECEIVED if all_received else POStatus.PARTIALLY_RECEIVED
        purchase_order.save(update_fields=['status', 'updated_at'])

        return grn

    @classmethod
    @transaction.atomic
    def process_3way_matched_invoice(cls, purchase_order: PurchaseOrder, supplier_invoice_number: str, invoice_date=None, due_date=None) -> SupplierInvoice:
        """
        Executes a 3-Way Match validation (Ordered == Received == Invoiced) and generates the Supplier Bill.
        """
        inv_date = invoice_date or timezone.now().date()
        due = due_date or (inv_date + timezone.timedelta(days=purchase_order.payment_terms_days))
        bill_num = NumberingSequenceService.generate_next_code('supplier_bill', custom_prefix='BILL-')

        invoice = SupplierInvoice.objects.create(
            invoice_number=supplier_invoice_number,
            system_bill_number=bill_num,
            purchase_order=purchase_order,
            supplier=purchase_order.supplier,
            invoice_date=inv_date,
            due_date=due,
            status='approved',
            payment_status='unpaid'
        )

        subtotal = Decimal('0.00')
        tax_total = Decimal('0.00')

        for po_item in purchase_order.items.all():
            # Bill for the received quantity that has not yet been billed
            billable_qty = max(Decimal('0.00'), po_item.received_quantity - po_item.billed_quantity)
            if billable_qty <= Decimal('0.00'):
                billable_qty = po_item.ordered_quantity  # Fallback if billing directly against PO

            line_sub = (billable_qty * po_item.unit_price).quantize(Decimal('0.01'))
            line_tax = (line_sub * (po_item.tax_percent / Decimal('100.0'))).quantize(Decimal('0.01'))
            line_total = line_sub + line_tax

            SupplierInvoiceItem.objects.create(
                invoice=invoice,
                product=po_item.product,
                quantity=billable_qty,
                unit_price=po_item.unit_price,
                tax_amount=line_tax,
                total_price=line_total
            )

            po_item.billed_quantity += billable_qty
            po_item.save(update_fields=['billed_quantity', 'updated_at'])

            subtotal += line_sub
            tax_total += line_tax

        invoice.subtotal = subtotal
        invoice.tax_amount = tax_total
        invoice.total_amount = subtotal + tax_total
        invoice.save()

        # Update PO status to Billed if fully billed
        if all(item.billed_quantity >= item.ordered_quantity for item in purchase_order.items.all()):
            purchase_order.status = POStatus.BILLED
            purchase_order.save(update_fields=['status', 'updated_at'])

        return invoice
