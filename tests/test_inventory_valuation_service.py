"""
Inventory Valuation Service Tests
Tests for FIFO and Moving Average inventory costing.
"""

import pytest
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone

from apps.inventory.inventory_valuation_service import InventoryValuationService, InventoryValuationError
from apps.inventory.models import Warehouse, StockLevel, CostLayer, InventoryMovement
from apps.products.models import Product, ProductCategory
from apps.organization.models import Company, Branch


@pytest.mark.django_db
class TestInventoryValuation(TestCase):
    """Test inventory valuation with FIFO and Moving Average."""
    
    def setUp(self):
        """Set up test data."""
        self.company = Company.objects.create(name="Test Company")
        self.branch = Branch.objects.create(company=self.company, name="Main Branch")
        
        # Create category
        self.category = ProductCategory.objects.create(code="ELECT", name="Electronics")
        
        # Create products
        self.product1 = Product.objects.create(
            sku="LAPTOP-001",
            name="Laptop Computer",
            category=self.category,
            standard_cost=Decimal('1000.00'),
            selling_price=Decimal('1500.00')
        )
        
        self.product2 = Product.objects.create(
            sku="MOUSE-001",
            name="Computer Mouse",
            category=self.category,
            standard_cost=Decimal('25.00'),
            selling_price=Decimal('50.00')
        )
        
        # Create warehouse
        self.warehouse = Warehouse.objects.create(
            company=self.company,
            branch=self.branch,
            code="WH-001",
            name="Main Warehouse"
        )
    
    def test_fifo_receipt_and_issuance(self):
        """Test FIFO costing with multiple receipts and issues."""
        today = timezone.now().date().isoformat()
        
        # First receipt: 10 units @ $100
        receipt1 = InventoryValuationService.record_purchase_receipt(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('10'),
            unit_cost=Decimal('100.00'),
            receipt_date=today,
            grn_number='GRN-001'
        )
        
        assert receipt1['total_cost'] == Decimal('1000.00')
        
        # Check stock level
        stock = StockLevel.objects.get(product_id=self.product1.id, warehouse_id=self.warehouse.id)
        assert stock.quantity_on_hand == Decimal('10')
        assert stock.average_unit_cost == Decimal('100.00')
        assert stock.total_cost == Decimal('1000.00')
        
        # Second receipt: 5 units @ $110
        receipt2 = InventoryValuationService.record_purchase_receipt(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('5'),
            unit_cost=Decimal('110.00'),
            receipt_date=today,
            grn_number='GRN-002'
        )
        
        stock.refresh_from_db()
        assert stock.quantity_on_hand == Decimal('15')
        # Average cost: (10*100 + 5*110) / 15 = 103.33
        expected_avg = (Decimal('1550.00') / Decimal('15')).quantize(Decimal('0.01'))
        assert stock.average_unit_cost == expected_avg
        
        # Issue 8 units (FIFO: should take 8 from first layer @$100)
        issue = InventoryValuationService.issue_goods_fifo(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('8'),
            issue_date=today,
            reference_number='SO-001'
        )
        
        assert issue['cogs'] == Decimal('800.00')  # 8 * 100
        assert len(issue['layers_consumed']) == 1
        
        stock.refresh_from_db()
        assert stock.quantity_on_hand == Decimal('7')  # 15 - 8
    
    def test_moving_average_costing(self):
        """Test Moving Average inventory costing method."""
        today = timezone.now().date().isoformat()
        
        # Receipt 1: 10 units @ $100
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product2.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('10'),
            unit_cost=Decimal('100.00'),
            receipt_date=today
        )
        
        # Receipt 2: 5 units @ $110
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product2.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('5'),
            unit_cost=Decimal('110.00'),
            receipt_date=today
        )
        
        stock = StockLevel.objects.get(product_id=self.product2.id, warehouse_id=self.warehouse.id)
        avg_cost = stock.average_unit_cost  # Should be 103.33
        
        # Issue 6 units using Moving Average
        issue = InventoryValuationService.issue_goods_moving_average(
            product_id=self.product2.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('6'),
            issue_date=today,
            reference_number='SO-002'
        )
        
        # COGS should be 6 * average_cost
        expected_cogs = Decimal('6') * avg_cost
        assert issue['cogs'] == expected_cogs
        assert issue['average_cost_per_unit'] == avg_cost
        
        stock.refresh_from_db()
        assert stock.quantity_on_hand == Decimal('9')  # 15 - 6
    
    def test_insufficient_stock_error(self):
        """Test that issuing more than available stock raises error."""
        today = timezone.now().date().isoformat()
        
        # Receipt: 5 units
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('5'),
            unit_cost=Decimal('100.00'),
            receipt_date=today
        )
        
        # Try to issue 10 units
        with pytest.raises(InventoryValuationError) as exc_info:
            InventoryValuationService.issue_goods_fifo(
                product_id=self.product1.id,
                warehouse_id=self.warehouse.id,
                quantity=Decimal('10'),
                issue_date=today
            )
        
        assert 'Insufficient stock' in str(exc_info.value)
    
    def test_inventory_revaluation(self):
        """Test inventory revaluation for obsolescence or price adjustment."""
        today = timezone.now().date().isoformat()
        
        # Receipt: 10 units @ $100
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('10'),
            unit_cost=Decimal('100.00'),
            receipt_date=today
        )
        
        stock = StockLevel.objects.get(product_id=self.product1.id, warehouse_id=self.warehouse.id)
        assert stock.total_cost == Decimal('1000.00')
        
        # Revalue to $90 per unit (e.g., due to market decline)
        revaluation = InventoryValuationService.revalue_inventory(
            product_id=self.product1.id,
            new_unit_cost=Decimal('90.00'),
            revaluation_date=today,
            reason='Market price decline'
        )
        
        assert revaluation['adjustment_amount'] == Decimal('-100.00')  # 10 * (90 - 100)
        
        stock.refresh_from_db()
        assert stock.average_unit_cost == Decimal('90.00')
        assert stock.total_cost == Decimal('900.00')
    
    def test_stock_valuation_report(self):
        """Test generation of inventory valuation report."""
        today = timezone.now().date().isoformat()
        
        # Create multiple receipts
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product1.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('10'),
            unit_cost=Decimal('1000.00'),
            receipt_date=today
        )
        
        InventoryValuationService.record_purchase_receipt(
            product_id=self.product2.id,
            warehouse_id=self.warehouse.id,
            quantity=Decimal('100'),
            unit_cost=Decimal('25.00'),
            receipt_date=today
        )
        
        # Generate report
        report = InventoryValuationService.get_stock_valuation_report(self.company.id)
        
        # Should have 3 lines (2 products + 1 total)
        assert len(report) == 3
        
        # Total row
        total_row = report[-1]
        assert total_row['product_sku'] == 'TOTAL'
        total_value = Decimal('10000.00') + Decimal('2500.00')  # 10*1000 + 100*25
        assert total_row['total_value'] == total_value
