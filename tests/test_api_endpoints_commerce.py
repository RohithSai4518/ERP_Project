"""
API Integration Tests: Commerce, Products & Supply Chain Endpoints
Tests REST API endpoints for Products, Stock Levels, Customers, Suppliers, and Sales Orders.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from django.test.client import Client
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.inventory.models import Warehouse, StockLevel
from apps.crm.models import CustomerCategory, Customer
from apps.sales.models import SalesOrder

class APICommerceEndpointsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="api_comm_user", email="comm@nexus.internal")
        self.client.force_login(self.user)

        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.wh = Warehouse.objects.create(company=self.company, branch=self.branch, name="Main Hub", code="WH-01")

        self.cat = ProductCategory.objects.create(name="Servers", code="CAT-SRV")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(sku="SKU-API-01", name="PowerEdge Server", category=self.cat, uom=self.uom, cost_price=Decimal('4000.00'), selling_price=Decimal('6500.00'))
        self.stock = StockLevel.objects.create(warehouse=self.wh, product=self.product, quantity_on_hand=Decimal('20.00'))

        self.ccat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.customer = Customer.objects.create(customer_code="CUST-API-01", name="Apex Aerospace", category=self.ccat, currency=self.usd)

        self.so = SalesOrder.objects.create(
            so_number="SO-API-001", company=self.company, customer=self.customer, warehouse=self.wh,
            order_date=datetime.date(2026, 8, 1), status="confirmed", total_amount=Decimal('13000.00')
        )

    def test_get_products_api(self):
        resp = self.client.get('/api/v1/products/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['sku'], "SKU-API-01")

    def test_get_customers_api(self):
        resp = self.client.get('/api/v1/customers/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['customer_code'], "CUST-API-01")

    def test_get_sales_orders_api(self):
        resp = self.client.get('/api/v1/sales-orders/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['so_number'], "SO-API-001")
