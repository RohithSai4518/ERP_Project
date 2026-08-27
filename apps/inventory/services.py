from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.products.models import Product, ProductVariant
from apps.notifications.services import NotificationService
from .models import (
    Warehouse, WarehouseLocation, StockLevel, StockMovement,
    MovementType, StockTransfer, StockTransferItem, StockTransferStatus,
    StockAdjustment, StockAdjustmentItem, StockAdjustmentStatus,
    StockValuationLayer
)

class InventoryService:
    """
    Transactional inventory management engine ensuring data consistency,
    FIFO valuation layer consumption, and stock transfer workflows.
    """

    @classmethod
    @transaction.atomic
    def record_receipt(cls, product: Product, warehouse: Warehouse, quantity: Decimal, unit_cost: Decimal, location: WarehouseLocation = None, reference_doc: str = '', user=None, notes: str = '') -> StockMovement:
        """
        Receives stock into a warehouse, increments stock level, logs ledger movement, and pushes a FIFO valuation layer.
        """
        if quantity <= Decimal('0.00'):
            raise ValueError("Receipt quantity must be strictly positive.")

        # Update or create StockLevel with row-locking
        stock_level, _ = StockLevel.objects.select_for_update().get_or_create(
            warehouse=warehouse,
            product=product,
            location=location,
            defaults={'quantity_on_hand': Decimal('0.00'), 'quantity_reserved': Decimal('0.00')}
        )
        stock_level.quantity_on_hand += quantity
        stock_level.save(update_fields=['quantity_on_hand', 'updated_at'])

        # Create FIFO Valuation Layer
        StockValuationLayer.objects.create(
            product=product,
            warehouse=warehouse,
            receipt_date=timezone.now(),
            quantity_original=quantity,
            quantity_remaining=quantity,
            unit_cost=unit_cost
        )

        # Record Ledger Movement
        movement_code = NumberingSequenceService.generate_next_code('stock_movement', custom_prefix='MOV-')
        total_cost = (quantity * unit_cost).quantize(Decimal('0.01'))

        movement = StockMovement.objects.create(
            movement_code=movement_code,
            movement_type=MovementType.RECEIPT,
            product=product,
            destination_warehouse=warehouse,
            destination_location=location,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
            reference_document=reference_doc,
            performed_by=user,
            notes=notes
        )

        return movement

    @classmethod
    @transaction.atomic
    def record_issue(cls, product: Product, warehouse: Warehouse, quantity: Decimal, location: WarehouseLocation = None, reference_doc: str = '', user=None, notes: str = '') -> tuple[StockMovement, Decimal]:
        """
        Issues/delivers stock from warehouse, decrements stock level, logs ledger movement,
        and exhausts FIFO cost layers to compute exact Cost of Goods Sold (COGS).
        """
        if quantity <= Decimal('0.00'):
            raise ValueError("Issue quantity must be strictly positive.")

        # Acquire lock on stock level
        try:
            stock_level = StockLevel.objects.select_for_update().get(
                warehouse=warehouse,
                product=product,
                location=location
            )
        except StockLevel.DoesNotExist:
            raise ValueError(f"No stock record found for product {product.sku} at warehouse {warehouse.code}.")

        if stock_level.quantity_available < quantity:
            raise ValueError(f"Insufficient stock for {product.sku} at {warehouse.code}. Available: {stock_level.quantity_available}, Requested: {quantity}")

        stock_level.quantity_on_hand -= quantity
        stock_level.save(update_fields=['quantity_on_hand', 'updated_at'])

        # Consume FIFO valuation layers to calculate COGS
        layers = StockValuationLayer.objects.select_for_update().filter(
            product=product,
            warehouse=warehouse,
            quantity_remaining__gt=Decimal('0.00')
        ).order_by('receipt_date')

        qty_to_consume = quantity
        total_cogs = Decimal('0.00')

        for layer in layers:
            if qty_to_consume <= Decimal('0.00'):
                break

            consumed = min(layer.quantity_remaining, qty_to_consume)
            layer.quantity_remaining -= consumed
            layer.save(update_fields=['quantity_remaining', 'updated_at'])

            total_cogs += (consumed * layer.unit_cost)
            qty_to_consume -= consumed

        # If layers were depleted or none existed, fallback to product cost price
        if qty_to_consume > Decimal('0.00'):
            total_cogs += (qty_to_consume * product.cost_price)

        unit_cost = (total_cogs / quantity).quantize(Decimal('0.01')) if quantity > 0 else Decimal('0.00')

        movement_code = NumberingSequenceService.generate_next_code('stock_movement', custom_prefix='MOV-')
        movement = StockMovement.objects.create(
            movement_code=movement_code,
            movement_type=MovementType.ISSUE,
            product=product,
            source_warehouse=warehouse,
            source_location=location,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cogs.quantize(Decimal('0.01')),
            reference_document=reference_doc,
            performed_by=user,
            notes=notes
        )

        # Check low-stock warning
        if stock_level.is_low_stock:
            cls._trigger_low_stock_notification(stock_level)

        return movement, total_cogs

    @classmethod
    def _trigger_low_stock_notification(cls, stock_level: StockLevel):
        """Sends in-app alert when stock drops to or below reorder threshold."""
        if stock_level.warehouse.manager:
            NotificationService.send_notification(
                recipient=stock_level.warehouse.manager,
                title="Low Stock Alert",
                message=f"Product {stock_level.product.sku} ({stock_level.product.name}) has reached reorder point at {stock_level.warehouse.code}. Current: {stock_level.quantity_on_hand}, Reorder Point: {stock_level.reorder_point}.",
                category='warning',
                link_url=f"/products/{stock_level.product.pk}/"
            )

    @classmethod
    @transaction.atomic
    def process_stock_transfer(cls, transfer: StockTransfer, user=None) -> StockTransfer:
        """
        Executes an approved inter-warehouse stock transfer:
        Deducts from source warehouse and increments destination warehouse.
        """
        for item in transfer.items.all():
            # Issue from source
            cls.record_issue(
                product=item.product,
                warehouse=transfer.source_warehouse,
                quantity=item.requested_quantity,
                reference_doc=transfer.transfer_code,
                user=user,
                notes=f"Transfer Out to {transfer.destination_warehouse.code}"
            )
            # Receive at destination
            cls.record_receipt(
                product=item.product,
                warehouse=transfer.destination_warehouse,
                quantity=item.requested_quantity,
                unit_cost=item.product.cost_price,
                reference_doc=transfer.transfer_code,
                user=user,
                notes=f"Transfer In from {transfer.source_warehouse.code}"
            )
            item.transferred_quantity = item.requested_quantity
            item.received_quantity = item.requested_quantity
            item.save()

        transfer.status = StockTransferStatus.COMPLETED
        transfer.transferred_at = timezone.now()
        transfer.received_at = timezone.now()
        transfer.save(update_fields=['status', 'transferred_at', 'received_at', 'updated_at'])

        return transfer

    @classmethod
    @transaction.atomic
    def apply_stock_adjustment(cls, adjustment: StockAdjustment, user=None) -> StockAdjustment:
        """
        Applies counted variance adjustments to stock balances and creates audit movements.
        """
        for item in adjustment.items.all():
            diff = item.difference_quantity
            if diff > Decimal('0.00'):
                # Positive gain
                cls.record_receipt(
                    product=item.product,
                    warehouse=adjustment.warehouse,
                    quantity=diff,
                    unit_cost=item.unit_cost or item.product.cost_price,
                    location=item.location,
                    reference_doc=adjustment.adjustment_code,
                    user=user,
                    notes=f"Inventory Adjustment Gain: {adjustment.get_reason_display()}"
                )
            elif diff < Decimal('0.00'):
                # Negative loss
                cls.record_issue(
                    product=item.product,
                    warehouse=adjustment.warehouse,
                    quantity=abs(diff),
                    location=item.location,
                    reference_doc=adjustment.adjustment_code,
                    user=user,
                    notes=f"Inventory Adjustment Loss: {adjustment.get_reason_display()}"
                )

        adjustment.status = StockAdjustmentStatus.APPROVED
        adjustment.approved_by = user
        adjustment.save(update_fields=['status', 'approved_by', 'updated_at'])

        return adjustment
