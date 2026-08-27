"""
Procurement Three-Way Match Service
Validates PO -> GRN -> Invoice matching for payment authorization.
Detects overages, shortages, and pricing discrepancies.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple
from django.db import transaction
from django.utils import timezone

from apps.core.models import TimeStampedModel
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, GoodsReceiptNote, GoodsReceiptItem, SupplierInvoice


class ProcurementMatchError(Exception):
    """Procurement three-way match validation error."""
    pass


class ThreeWayMatchService:
    """
    Purchase Order -> Goods Receipt Note -> Supplier Invoice matching engine.
    Enforces quantity and pricing validations before payment authorization.
    """

    # Match status codes
    MATCHED = 'matched'
    QUANTITY_VARIANCE = 'qty_variance'
    PRICE_VARIANCE = 'price_variance'
    BOTH_VARIANCE = 'both_variance'
    UNMATCHED = 'unmatched'

    # Variance tolerance thresholds (in percentage)
    DEFAULT_QTY_VARIANCE_THRESHOLD = Decimal('2.00')  # 2% quantity tolerance
    DEFAULT_PRICE_VARIANCE_THRESHOLD = Decimal('5.00')  # 5% price tolerance

    @staticmethod
    @transaction.atomic
    def create_purchase_order(
        company_id: int,
        supplier_id: int,
        po_date: str,
        delivery_date: str,
        currency_id: int,
        line_items: List[Dict],
        terms_days: int = 30
    ) -> Dict:
        """
        Create purchase order with line items.
        
        Args:
            company_id: Company ID
            supplier_id: Supplier/Vendor ID
            po_date: PO creation date (YYYY-MM-DD)
            delivery_date: Expected delivery date
            currency_id: Currency for this PO
            line_items: List of dicts with product_id, quantity, unit_price, description
            terms_days: Payment terms in days
            
        Returns:
            Dict with PO details and number
        """
        from apps.procurement.models import PurchaseOrder, PurchaseOrderLine
        from apps.core.services import NumberingSequenceService
        
        # Generate PO number
        po_number = NumberingSequenceService.generate_next_code('purchase_order')
        
        total_po_amount = Decimal('0.00')
        po_lines_created = []
        
        # Create PO
        po = PurchaseOrder.objects.create(
            company_id=company_id,
            supplier_id=supplier_id,
            po_number=po_number,
            po_date=po_date,
            expected_delivery_date=delivery_date,
            currency_id=currency_id,
            payment_terms_days=terms_days,
            status='draft'
        )
        
        # Create PO lines
        for idx, line_data in enumerate(line_items):
            product_id = line_data.get('product_id')
            quantity = Decimal(str(line_data.get('quantity', '0')))
            unit_price = Decimal(str(line_data.get('unit_price', '0')))
            description = line_data.get('description', '')
            
            if quantity <= 0 or unit_price < 0:
                raise ProcurementMatchError(f"Invalid quantity or price in line {idx + 1}")
            
            line_total = (quantity * unit_price).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            po_line = PurchaseOrderLine.objects.create(
                purchase_order=po,
                product_id=product_id,
                description=description,
                ordered_quantity=quantity,
                unit_price=unit_price,
                line_amount=line_total,
                received_quantity=Decimal('0.00'),
                invoiced_quantity=Decimal('0.00')
            )
            
            po_lines_created.append({
                'line_id': po_line.id,
                'product_id': product_id,
                'ordered_qty': quantity,
                'unit_price': unit_price,
                'line_total': line_total
            })
            
            total_po_amount += line_total
        
        # Update PO total
        po.total_amount = total_po_amount
        po.save(update_fields=['total_amount'])
        
        return {
            'po_id': po.id,
            'po_number': po_number,
            'supplier_id': supplier_id,
            'po_date': po_date,
            'total_amount': total_po_amount,
            'currency_id': currency_id,
            'lines': po_lines_created
        }

    @staticmethod
    @transaction.atomic
    def receive_goods(
        po_id: int,
        grn_date: str,
        grn_lines: List[Dict],
        warehouse_id: int = None
    ) -> Dict:
        """
        Receive goods against PO and create Goods Receipt Note.
        
        Args:
            po_id: Purchase Order ID
            grn_date: Goods receipt date
            grn_lines: List of dicts with po_line_id, received_quantity, notes
            warehouse_id: Warehouse to receive into
            
        Returns:
            Dict with GRN details and validation results
        """
        from apps.procurement.models import GoodsReceiptNote, GRNLine, PurchaseOrder
        from apps.core.services import NumberingSequenceService
        from apps.inventory.inventory_valuation_service import InventoryValuationService
        
        po = PurchaseOrder.objects.get(id=po_id)
        
        # Generate GRN number
        grn_number = NumberingSequenceService.generate_next_code('goods_receipt')
        
        # Create GRN
        grn = GoodsReceiptNote.objects.create(
            purchase_order=po,
            grn_number=grn_number,
            receipt_date=grn_date,
            warehouse_id=warehouse_id or po.warehouse_id,
            status='pending_match'
        )
        
        grn_lines_created = []
        total_grn_amount = Decimal('0.00')
        
        for grn_line_data in grn_lines:
            po_line_id = grn_line_data.get('po_line_id')
            received_qty = Decimal(str(grn_line_data.get('received_quantity', '0')))
            notes = grn_line_data.get('notes', '')
            
            po_line = PurchaseOrderItem.objects.get(id=po_line_id)
            
            # Check for overages (typically 5-10% tolerance allowed)
            overage_qty = received_qty - po_line.ordered_quantity
            if overage_qty > 0:
                allowed_overage = (po_line.ordered_quantity * Decimal('0.05')).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP
                )
                if overage_qty > allowed_overage:
                    raise ProcurementMatchError(
                        f"Received quantity {received_qty} exceeds PO quantity "
                        f"{po_line.ordered_quantity} by {overage_qty} units"
                    )
            
            # Create GRN line
            grn_line = GRNLine.objects.create(
                grn=grn,
                po_line=po_line,
                received_quantity=received_qty,
                receipt_notes=notes
            )
            
            # Update PO line received quantity
            po_line.received_quantity += received_qty
            po_line.save(update_fields=['received_quantity'])
            
            # Record inventory movement
            line_total = (received_qty * po_line.unit_price).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
            
            InventoryValuationService.record_purchase_receipt(
                product_id=po_line.product_id,
                warehouse_id=warehouse_id or po.warehouse_id,
                quantity=received_qty,
                unit_cost=po_line.unit_price,
                receipt_date=grn_date,
                grn_number=grn_number
            )
            
            total_grn_amount += line_total
            
            grn_lines_created.append({
                'grn_line_id': grn_line.id,
                'po_line_id': po_line_id,
                'product_id': po_line.product_id,
                'received_qty': received_qty,
                'line_total': line_total
            })
        
        grn.save()
        
        return {
            'grn_id': grn.id,
            'grn_number': grn_number,
            'po_id': po_id,
            'receipt_date': grn_date,
            'total_amount': total_grn_amount,
            'lines': grn_lines_created
        }

    @staticmethod
    @transaction.atomic
    def create_supplier_invoice(
        po_id: int,
        supplier_id: int,
        invoice_date: str,
        invoice_number: str,
        invoice_lines: List[Dict],
        currency_id: int = None
    ) -> Tuple[Dict, List[Dict]]:
        """
        Create supplier invoice and perform 3-way match.
        
        Args:
            po_id: Purchase Order ID
            supplier_id: Supplier ID
            invoice_date: Invoice date
            invoice_number: Supplier invoice number
            invoice_lines: List of dicts with po_line_id, invoiced_qty, invoiced_price
            currency_id: Currency (defaults to PO currency)
            
        Returns:
            Tuple of (invoice details dict, match result list)
        """
        from apps.procurement.models import (
            SupplierInvoice, SupplierInvoiceLine, PurchaseOrderLine,
            ThreeWayMatchResult
        )
        
        po = PurchaseOrder.objects.get(id=po_id)
        currency_id = currency_id or po.currency_id
        
        # Create invoice
        invoice = SupplierInvoice.objects.create(
            purchase_order=po,
            supplier_id=supplier_id,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            currency_id=currency_id,
            status='received'
        )
        
        total_invoice_amount = Decimal('0.00')
        match_results = []
        
        for invoice_line_data in invoice_lines:
            po_line_id = invoice_line_data.get('po_line_id')
            invoiced_qty = Decimal(str(invoice_line_data.get('invoiced_quantity', '0')))
            invoiced_price = Decimal(str(invoice_line_data.get('invoiced_price', '0')))
            
            po_line = PurchaseOrderLine.objects.get(id=po_line_id)
            
            # Create invoice line
            invoice_line = SupplierInvoiceLine.objects.create(
                supplier_invoice=invoice,
                po_line=po_line,
                invoiced_quantity=invoiced_qty,
                unit_price=invoiced_price,
                line_amount=(invoiced_qty * invoiced_price).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP
                )
            )
            
            # Update PO line invoiced quantity
            po_line.invoiced_quantity += invoiced_qty
            po_line.save(update_fields=['billed_quantity'])
            
            total_invoice_amount += invoice_line.line_amount
            
            # Perform 3-way match
            match_result = ThreeWayMatchService._validate_match(
                po_line=po_line,
                received_qty=po_line.received_quantity,
                invoiced_qty=invoiced_qty,
                invoiced_price=invoiced_price
            )
            
            ThreeWayMatchResult.objects.create(
                po_line=po_line,
                invoice_line=invoice_line,
                match_status=match_result['status'],
                qty_variance=match_result['qty_variance'],
                price_variance=match_result['price_variance'],
                comments=match_result['comments']
            )
            
            match_results.append(match_result)
        
        invoice.total_amount = total_invoice_amount
        invoice.save(update_fields=['total_amount'])
        
        # Determine invoice approval status based on matches
        failed_matches = [m for m in match_results if m['status'] != 'matched']
        invoice.status = 'pending_approval' if failed_matches else 'approved'
        invoice.save(update_fields=['status'])
        
        return (
            {
                'invoice_id': invoice.id,
                'invoice_number': invoice_number,
                'po_id': po_id,
                'supplier_id': supplier_id,
                'invoice_date': invoice_date,
                'total_amount': total_invoice_amount,
                'approval_status': invoice.approval_status
            },
            match_results
        )

    @staticmethod
    def _validate_match(
        po_line,
        received_qty: Decimal,
        invoiced_qty: Decimal,
        invoiced_price: Decimal,
        qty_threshold: Decimal = None,
        price_threshold: Decimal = None
    ) -> Dict:
        """
        Validate single line 3-way match: PO -> GRN -> Invoice.
        
        Args:
            po_line: PurchaseOrderLine object
            received_qty: Quantity received on GRN
            invoiced_qty: Quantity on invoice
            invoiced_price: Unit price on invoice
            qty_threshold: Quantity variance threshold % (defaults to 2%)
            price_threshold: Price variance threshold % (defaults to 5%)
            
        Returns:
            Dict with match status and variance details
        """
        qty_threshold = qty_threshold or ThreeWayMatchService.DEFAULT_QTY_VARIANCE_THRESHOLD
        price_threshold = price_threshold or ThreeWayMatchService.DEFAULT_PRICE_VARIANCE_THRESHOLD
        
        status = ThreeWayMatchService.MATCHED
        comments = []
        qty_variance = Decimal('0.00')
        price_variance = Decimal('0.00')
        
        # Validate quantity match: Invoiced = Received = PO
        if invoiced_qty != received_qty:
            qty_variance = abs(invoiced_qty - received_qty)
            qty_variance_pct = (qty_variance / received_qty * 100) if received_qty > 0 else Decimal('0.00')
            
            if qty_variance > Decimal('0.00'):
                status = ThreeWayMatchService.QUANTITY_VARIANCE
                comments.append(
                    f"Quantity variance: Invoiced {invoiced_qty} vs "
                    f"Received {received_qty} ({qty_variance_pct:.2f}%)"
                )
        
        # Validate price match: Invoiced = PO
        if invoiced_price != po_line.unit_price:
            price_variance = abs(invoiced_price - po_line.unit_price)
            price_variance_pct = (price_variance / po_line.unit_price * 100) if po_line.unit_price > 0 else Decimal('0.00')
            
            if price_variance > Decimal('0.00'):
                if status == ThreeWayMatchService.QUANTITY_VARIANCE:
                    status = ThreeWayMatchService.BOTH_VARIANCE
                else:
                    status = ThreeWayMatchService.PRICE_VARIANCE
                comments.append(
                    f"Price variance: Invoiced ${invoiced_price} vs "
                    f"PO ${po_line.unit_price} ({price_variance_pct:.2f}%)"
                )
        
        return {
            'status': status,
            'qty_variance': qty_variance,
            'price_variance': price_variance,
            'comments': ' | '.join(comments) if comments else 'Match OK',
            'po_line_id': po_line.id,
            'po_qty': po_line.ordered_quantity,
            'po_price': po_line.unit_price,
            'received_qty': received_qty,
            'invoiced_qty': invoiced_qty,
            'invoiced_price': invoiced_price
        }
