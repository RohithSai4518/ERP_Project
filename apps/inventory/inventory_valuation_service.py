"""
Inventory Valuation Service
Supports FIFO (First-In-First-Out) and Moving Average cost calculation methods.
Tracks cost layers and generates COGS with proper cutoff procedures.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple
from datetime import datetime
from django.db import transaction
from django.utils import timezone
from django.db.models import Sum, Q, F

from apps.core.models import TimeStampedModel


class InventoryValuationError(Exception):
    """Inventory valuation business logic error."""
    pass


class InventoryValuationService:
    """
    FIFO and Moving Average inventory costing engine.
    Maintains cost layers and calculates weighted average unit costs.
    """

    # Valuation methods supported
    FIFO = 'fifo'
    MOVING_AVERAGE = 'moving_average'
    WEIGHTED_AVERAGE = 'weighted_average'

    @staticmethod
    @transaction.atomic
    def record_purchase_receipt(
        product_id: int,
        warehouse_id: int,
        quantity: Decimal,
        unit_cost: Decimal,
        receipt_date: str,
        grn_number: str = '',
        batch_number: str = ''
    ) -> Dict:
        """
        Record inventory receipt and create cost layer.
        
        Args:
            product_id: Product ID
            warehouse_id: Warehouse ID for storage
            quantity: Units received
            unit_cost: Cost per unit
            receipt_date: Receipt date (YYYY-MM-DD)
            grn_number: Optional GRN reference
            batch_number: Optional batch lot number
            
        Returns:
            Dict with receipt details and total cost
        """
        from apps.inventory.models import InventoryMovement, StockLevel, CostLayer
        
        # Validate inputs
        if quantity <= 0:
            raise InventoryValuationError("Receipt quantity must be positive")
        if unit_cost < 0:
            raise InventoryValuationError("Unit cost cannot be negative")
        
        total_cost = (quantity * unit_cost).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Update / get stock level
        stock_level, created = StockLevel.objects.get_or_create(
            product_id=product_id,
            warehouse_id=warehouse_id,
            defaults={'quantity_on_hand': 0, 'quantity_reserved': 0}
        )
        
        # Create cost layer (for FIFO tracking)
        cost_layer = CostLayer.objects.create(
            stock_level=stock_level,
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity_received=quantity,
            quantity_remaining=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
            layer_date=receipt_date,
            batch_number=batch_number,
            receipt_reference=grn_number
        )
        
        # Record movement
        InventoryMovement.objects.create(
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type='receipt',
            quantity=quantity,
            unit_cost=unit_cost,
            total_amount=total_cost,
            reference_number=grn_number,
            movement_date=receipt_date
        )
        
        stock_level.quantity_on_hand += quantity
        stock_level.unit_cost = unit_cost
        stock_level.save()
        
        return {
            'cost_layer_id': cost_layer.id,
            'product_id': product_id,
            'warehouse_id': warehouse_id,
            'quantity': quantity,
            'unit_cost': unit_cost,
            'total_cost': total_cost,
            'layer_date': receipt_date
        }

    @staticmethod
    @transaction.atomic
    def issue_goods_fifo(
        product_id: int,
        warehouse_id: int,
        quantity: Decimal,
        issue_date: str,
        reference_number: str = '',
        customer_name: str = ''
    ) -> Dict:
        """
        Issue goods using FIFO method (consume oldest cost layers first).
        
        Args:
            product_id: Product ID
            warehouse_id: Warehouse to issue from
            quantity: Units to issue
            issue_date: Issue date
            reference_number: Sales/Transfer reference
            customer_name: Optional customer identifier
            
        Returns:
            Dict with COGS details and cost layers consumed
        """
        from apps.inventory.models import StockLevel, CostLayer, InventoryMovement
        
        # Get stock level
        stock_level = StockLevel.objects.get(product_id=product_id, warehouse_id=warehouse_id)
        if stock_level.quantity_on_hand < quantity:
            raise InventoryValuationError(
                f"Insufficient stock: have {stock_level.quantity_on_hand}, "
                f"requested {quantity}"
            )
        
        # Get FIFO cost layers (oldest first)
        cost_layers = CostLayer.objects.filter(
            product_id=product_id,
            warehouse_id=warehouse_id,
            remaining_quantity__gt=0
        ).order_by('receipt_date', 'id')  # FIFO: consume by date
        
        total_cogs = Decimal('0.00')
        layers_consumed = []
        remaining_qty = quantity
        
        for layer in cost_layers:
            if remaining_qty <= 0:
                break
            
            # Determine quantity to consume from this layer
            qty_to_consume = min(remaining_qty, layer.remaining_quantity)
            layer_cogs = (qty_to_consume * layer.unit_cost).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
            
            # Update cost layer
            layer.remaining_quantity -= qty_to_consume
            layer.save(update_fields=['remaining_quantity'])
            
            total_cogs += layer_cogs
            remaining_qty -= qty_to_consume
            
            layers_consumed.append({
                'layer_id': layer.id,
                'layer_date': layer.layer_date,
                'unit_cost': layer.unit_cost,
                'quantity_consumed': qty_to_consume,
                'cogs': layer_cogs
            })
        
        # Record movement (negative quantity = outbound)
        InventoryMovement.objects.create(
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type='issue',
            quantity=-quantity,
            unit_cost=total_cogs / quantity if quantity > 0 else Decimal('0.00'),
            total_amount=-total_cogs,
            reference_number=reference_number,
            movement_date=issue_date
        )
        
        # Update stock level
        stock_level.quantity_on_hand -= quantity
        stock_level.total_cost -= total_cogs
        stock_level.save()
        
        return {
            'product_id': product_id,
            'warehouse_id': warehouse_id,
            'quantity_issued': quantity,
            'cogs': total_cogs,
            'average_cost_per_unit': (total_cogs / quantity).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            'layers_consumed': layers_consumed,
            'reference_number': reference_number
        }

    @staticmethod
    @transaction.atomic
    def issue_goods_moving_average(
        product_id: int,
        warehouse_id: int,
        quantity: Decimal,
        issue_date: str,
        reference_number: str = '',
        customer_name: str = ''
    ) -> Dict:
        """
        Issue goods using Moving Average costing method.
        Uses current average unit cost at time of issue.
        
        Args:
            product_id: Product ID
            warehouse_id: Warehouse to issue from
            quantity: Units to issue
            issue_date: Issue date
            reference_number: Sales/Transfer reference
            customer_name: Optional customer identifier
            
        Returns:
            Dict with COGS and average cost used
        """
        from apps.inventory.models import StockLevel, InventoryMovement
        
        # Get stock level
        stock_level = StockLevel.objects.get(product_id=product_id, warehouse_id=warehouse_id)
        if stock_level.quantity_on_hand < quantity:
            raise InventoryValuationError(
                f"Insufficient stock: have {stock_level.quantity_on_hand}, "
                f"requested {quantity}"
            )
        
        # Moving average: use current avg cost at time of issue
        average_cost = stock_level.average_unit_cost
        total_cogs = (quantity * average_cost).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Record movement
        InventoryMovement.objects.create(
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type='issue',
            quantity=-quantity,
            unit_cost=average_cost,
            total_amount=-total_cogs,
            reference_number=reference_number,
            movement_date=issue_date
        )
        
        # Update stock level
        stock_level.quantity_on_hand -= quantity
        stock_level.total_cost -= total_cogs
        stock_level.average_unit_cost = (
            stock_level.total_cost / stock_level.quantity_on_hand
            if stock_level.quantity_on_hand > 0 else Decimal('0.00')
        )
        stock_level.save()
        
        return {
            'product_id': product_id,
            'warehouse_id': warehouse_id,
            'quantity_issued': quantity,
            'cogs': total_cogs,
            'average_cost_per_unit': average_cost,
            'reference_number': reference_number,
            'method': 'Moving Average'
        }

    @staticmethod
    def get_stock_valuation_report(
        company_id: int,
        warehouse_id: int = None,
        as_of_date: str = None
    ) -> List[Dict]:
        """
        Generate inventory valuation report showing all stock with COGS.
        
        Args:
            company_id: Company ID
            warehouse_id: Optional warehouse filter
            as_of_date: Optional valuation date
            
        Returns:
            List of dicts with product, quantity, unit cost, total cost
        """
        from apps.inventory.models import StockLevel
        from apps.products.models import Product
        
        query = StockLevel.objects.select_related('product', 'warehouse').filter(
            warehouse__company_id=company_id,
            quantity_on_hand__gt=0
        )
        
        if warehouse_id:
            query = query.filter(warehouse_id=warehouse_id)
        
        valuation_report = []
        total_inventory_value = Decimal('0.00')
        
        for stock in query.order_by('product__sku'):
            total_cost = stock.total_cost
            valuation_report.append({
                'product_sku': stock.product.sku,
                'product_name': stock.product.name,
                'warehouse_code': stock.warehouse.code,
                'quantity_on_hand': stock.quantity_on_hand,
                'unit_cost': stock.average_unit_cost,
                'total_value': total_cost
            })
            total_inventory_value += total_cost
        
        # Add summary row
        valuation_report.append({
            'product_sku': 'TOTAL',
            'product_name': 'Total Inventory Value',
            'warehouse_code': '',
            'quantity_on_hand': '',
            'unit_cost': '',
            'total_value': total_inventory_value
        })
        
        return valuation_report

    @staticmethod
    def revalue_inventory(
        product_id: int,
        new_unit_cost: Decimal,
        revaluation_date: str,
        reason: str = 'Revaluation'
    ) -> Dict:
        """
        Revalue inventory to new unit cost (e.g., for obsolescence, inflation adjustment).
        Records valuation adjustment in GL.
        
        Args:
            product_id: Product to revalue
            new_unit_cost: New cost per unit
            revaluation_date: Date of revaluation
            reason: Reason for revaluation
            
        Returns:
            Dict with adjustment details
        """
        from apps.inventory.models import StockLevel, StockValuationLayer, InventoryValuationAdjustment
        
        stock_level = StockLevel.objects.get(product_id=product_id)
        old_total_cost = stock_level.total_cost
        new_total_cost = stock_level.quantity_on_hand * new_unit_cost
        adjustment = new_total_cost - old_total_cost
        
        # Record adjustment
        InventoryValuationAdjustment.objects.create(
            product_id=product_id,
            old_unit_cost=stock_level.average_unit_cost,
            new_unit_cost=new_unit_cost,
            quantity_on_hand=stock_level.quantity_on_hand,
            adjustment_amount=adjustment,
            reason=reason,
            adjustment_date=revaluation_date
        )
        
        # Update cost layers and stock level
        StockValuationLayer.objects.filter(product_id=product_id).update(unit_cost=new_unit_cost)
        stock_level.average_unit_cost = new_unit_cost
        stock_level.total_cost = new_total_cost
        stock_level.save()
        
        return {
            'product_id': product_id,
            'old_unit_cost': stock_level.average_unit_cost,
            'new_unit_cost': new_unit_cost,
            'quantity_on_hand': stock_level.quantity_on_hand,
            'adjustment_amount': adjustment,
            'reason': reason
        }
