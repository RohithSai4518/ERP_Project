"""
API Integration Tests: Core, Identity & Organization Endpoints
Tests REST API endpoints for Companies, Branches, Departments, and Currency exchanges.
"""

from decimal import Decimal
from django.test import TestCase
from django.test.client import Client
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency

class APICoreEndpointsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="api_core_user", email="core@nexus.internal", password="SecureApiPassword2026!")
        self.client.force_login(self.user)

        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Technologies", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-NYC", city="New York", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Engineering", code="DEP-ENG")

    def test_get_companies_api(self):
        resp = self.client.get('/api/v1/companies/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['name'], "Nexus Enterprise Technologies")

    def test_get_branches_api(self):
        resp = self.client.get('/api/v1/branches/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['code'], "BR-NYC")

    def test_get_departments_api(self):
        resp = self.client.get('/api/v1/departments/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['code'], "DEP-ENG")
