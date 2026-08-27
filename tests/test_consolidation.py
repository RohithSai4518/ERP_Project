"""
Unit Tests for apps.accounting.consolidation:
Tests Multi-Entity Financial Consolidation and Intercompany Elimination logic.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.consolidation import MultiEntityConsolidationEngine

class ConsolidationTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.parent = Company.objects.create(name="Parent Holding Inc.", base_currency=self.usd)
        self.sub1 = Company.objects.create(name="Subsidiary Alpha LLC", base_currency=self.usd)
        self.sub2 = Company.objects.create(name="Subsidiary Beta Corp", base_currency=self.usd)

    def test_group_consolidation_structure(self):
        eliminations = {
            'intercompany_revenue': Decimal('50000.00'),
            'intercompany_ar_ap': Decimal('20000.00'),
        }

        res = MultiEntityConsolidationEngine.consolidate_group_statements(
            parent_company=self.parent,
            subsidiary_companies=[self.sub1, self.sub2],
            intercompany_eliminations=eliminations
        )

        self.assertEqual(res['parent_company'], "Parent Holding Inc.")
        self.assertEqual(res['subsidiaries_count'], 2)
        self.assertIn('consolidated_results', res)
        self.assertEqual(
            res['eliminations_applied']['intercompany_revenue_elimination'],
            Decimal('50000.00')
        )
