"""
Unit Tests for apps.api:
REST API endpoints, JWT/Session authentication, and ViewSets for ERP resources.
"""

from decimal import Decimal
from django.test import TestCase, Client
from apps.accounts.models import User
from apps.organization.models import Company, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product

class APITestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="api_user", password="ApiPassword2026!", is_staff=True)
        self.client.force_login(self.user)

        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

        self.cat = ProductCategory.objects.create(name="Servers", code="CAT-SRV")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")
        self.product = Product.objects.create(
            sku="SKU-API-01",
            name="API Test Server",
            category=self.cat,
            uom=self.uom,
            cost_price=Decimal('100.00'),
            selling_price=Decimal('200.00')
        )

    def test_products_api_endpoint(self):
        response = self.client.get('/api/v1/products/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['sku'], "SKU-API-01")

    def test_customers_api_endpoint(self):
        response = self.client.get('/api/v1/customers/')
        self.assertEqual(response.status_code, 200)

    def test_accounting_accounts_api_endpoint(self):
        response = self.client.get('/api/v1/accounts/')
        self.assertEqual(response.status_code, 200)
