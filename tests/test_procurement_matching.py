"""
Procurement Three-Way Match Service Tests
Tests for PO -> GRN -> Invoice matching and validation.
"""

import pytest
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone

from apps.procurement.three_way_match_service import ThreeWayMatchService, ProcurementMatchError
from apps.procurement.models import (
    Supplier, SupplierCategory, PurchaseOrder, PurchaseOrderLine,
    GoodsReceiptNote, SupplierInvoice
)
from apps.products.models import Product, ProductCategory
from apps.organization.models import Company, Department
from apps.inventory.models import Warehouse


@pytest.mark.django_db
class TestThreeWayMatch(TestCase):
    """Test procurement 3-way matching for PO, GRN, and Invoice."""
    
    def setUp(self):
        """Set up test data."""
        self.company = Company.objects.create(name="Test Company")
        
        # Create supplier
        self.supplier_category = SupplierCategory.objects.create(
            code="RAW",
            name="Raw Materials"
        )
        
        self.supplier = Supplier.objects.create(
            company=self.company,
            supplier_code="SUP-001",
            name="Test Supplier",
            category=self.supplier_category,
            payment_terms_days=30
        )
        
        # Create products
        self.category = ProductCategory.objects.create(code="MFGL", name="Manufacturing")
        
        self.product1 = Product.objects.create(
            sku="RAW-STEEL",
            name="Raw Steel",
            category=self.category,
            standard_cost=Decimal('100.00'),
            selling_price=Decimal('150.00')
        )
        
        self.product2 = Product.objects.create(
            sku="RAW-PLASTIC",
            name="Raw Plastic",
            category=self.category,
            standard_cost=Decimal('50.00'),
            selling_price=Decimal('75.00')
        )
        
        # Create warehouse
        self.warehouse = Warehouse.objects.create(
            company=self.company,
            code="WH-001",
            name="Receiving"
        )
    
    def test_create_purchase_order(self):
        """Test creating a purchase order with multiple line items."""
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00'),
                    'description': 'Raw Steel Sheets'
                },
                {
                    'product_id': self.product2.id,
                    'quantity': Decimal('50'),
                    'unit_price': Decimal('50.00'),
                    'description': 'Raw Plastic Pellets'
                }
            ]
        )
        
        assert po_data['po_number'] is not None
        assert po_data['total_amount'] == Decimal('12500.00')  # 100*100 + 50*50
        assert len(po_data['lines']) == 2
        
        # Verify PO in database
        po = PurchaseOrder.objects.get(id=po_data['po_id'])
        assert po.supplier_id == self.supplier.id
        assert po.total_amount == Decimal('12500.00')
        assert po.lines.count() == 2
    
    def test_receive_goods_against_po(self):
        """Test receiving goods and creating GRN."""
        # Create PO first
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00'),
                    'description': 'Raw Steel Sheets'
                }
            ]
        )
        
        po_id = po_data['po_id']
        po_line_id = po_data['lines'][0]['line_id']
        
        # Receive goods
        grn_data = ThreeWayMatchService.receive_goods(
            po_id=po_id,
            grn_date='2026-02-10',
            grn_lines=[
                {
                    'po_line_id': po_line_id,
                    'received_quantity': Decimal('100'),
                    'notes': 'All items received in good condition'
                }
            ],
            warehouse_id=self.warehouse.id
        )
        
        assert grn_data['grn_number'] is not None
        assert grn_data['total_amount'] == Decimal('10000.00')  # 100 * 100
        
        # Verify GRN in database
        grn = GoodsReceiptNote.objects.get(id=grn_data['grn_id'])
        assert grn.purchase_order_id == po_id
        assert grn.lines.count() == 1
    
    def test_three_way_match_perfect(self):
        """Test perfect 3-way match: PO = GRN = Invoice."""
        # Create and receive PO
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00')
                }
            ]
        )
        
        po_id = po_data['po_id']
        po_line_id = po_data['lines'][0]['line_id']
        
        # Receive goods
        grn_data = ThreeWayMatchService.receive_goods(
            po_id=po_id,
            grn_date='2026-02-10',
            grn_lines=[
                {
                    'po_line_id': po_line_id,
                    'received_quantity': Decimal('100')
                }
            ],
            warehouse_id=self.warehouse.id
        )
        
        # Create invoice with matching quantities and prices
        invoice_data, match_results = ThreeWayMatchService.create_supplier_invoice(
            po_id=po_id,
            supplier_id=self.supplier.id,
            invoice_date='2026-02-15',
            invoice_number='INV-2026-001',
            invoice_lines=[
                {
                    'po_line_id': po_line_id,
                    'invoiced_quantity': Decimal('100'),
                    'invoiced_price': Decimal('100.00')
                }
            ],
            currency_id=1
        )
        
        assert invoice_data['approval_status'] == 'approved'
        assert len(match_results) == 1
        assert match_results[0]['status'] == 'matched'
    
    def test_three_way_match_quantity_variance(self):
        """Test 3-way match with quantity variance within tolerance."""
        # Create PO for 100 units
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00')
                }
            ]
        )
        
        po_id = po_data['po_id']
        po_line_id = po_data['lines'][0]['line_id']
        
        # Receive 100 units
        ThreeWayMatchService.receive_goods(
            po_id=po_id,
            grn_date='2026-02-10',
            grn_lines=[
                {
                    'po_line_id': po_line_id,
                    'received_quantity': Decimal('100')
                }
            ],
            warehouse_id=self.warehouse.id
        )
        
        # Invoice for 98 units (2% variance, within default 2% threshold, should fail)
        invoice_data, match_results = ThreeWayMatchService.create_supplier_invoice(
            po_id=po_id,
            supplier_id=self.supplier.id,
            invoice_date='2026-02-15',
            invoice_number='INV-2026-001',
            invoice_lines=[
                {
                    'po_line_id': po_line_id,
                    'invoiced_quantity': Decimal('98'),
                    'invoiced_price': Decimal('100.00')
                }
            ]
        )
        
        # Should have quantity variance
        assert match_results[0]['status'] == 'qty_variance'
        assert invoice_data['approval_status'] == 'pending_approval'
    
    def test_three_way_match_price_variance(self):
        """Test 3-way match with price variance."""
        # Create PO at $100
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00')
                }
            ]
        )
        
        po_id = po_data['po_id']
        po_line_id = po_data['lines'][0]['line_id']
        
        # Receive at $100
        ThreeWayMatchService.receive_goods(
            po_id=po_id,
            grn_date='2026-02-10',
            grn_lines=[
                {
                    'po_line_id': po_line_id,
                    'received_quantity': Decimal('100')
                }
            ],
            warehouse_id=self.warehouse.id
        )
        
        # Invoice at $110 (10% increase, exceeds 5% threshold)
        invoice_data, match_results = ThreeWayMatchService.create_supplier_invoice(
            po_id=po_id,
            supplier_id=self.supplier.id,
            invoice_date='2026-02-15',
            invoice_number='INV-2026-001',
            invoice_lines=[
                {
                    'po_line_id': po_line_id,
                    'invoiced_quantity': Decimal('100'),
                    'invoiced_price': Decimal('110.00')
                }
            ]
        )
        
        # Should have price variance
        assert match_results[0]['status'] == 'price_variance'
        assert invoice_data['approval_status'] == 'pending_approval'
    
    def test_receive_goods_with_overage(self):
        """Test receiving more than PO quantity."""
        po_data = ThreeWayMatchService.create_purchase_order(
            company_id=self.company.id,
            supplier_id=self.supplier.id,
            po_date='2026-01-15',
            delivery_date='2026-02-15',
            currency_id=1,
            line_items=[
                {
                    'product_id': self.product1.id,
                    'quantity': Decimal('100'),
                    'unit_price': Decimal('100.00')
                }
            ]
        )
        
        po_id = po_data['po_id']
        po_line_id = po_data['lines'][0]['line_id']
        
        # Try to receive 110 units (10% overage, exceeds 5% default tolerance)
        with pytest.raises(ProcurementMatchError) as exc_info:
            ThreeWayMatchService.receive_goods(
                po_id=po_id,
                grn_date='2026-02-10',
                grn_lines=[
                    {
                        'po_line_id': po_line_id,
                        'received_quantity': Decimal('110')
                    }
                ]
            )
        
        assert 'exceeds PO quantity' in str(exc_info.value)
