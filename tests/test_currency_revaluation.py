"""
Unit Tests for apps.accounting.currency_revaluation:
Tests Mark-to-Market FX Variance, Unrealized Gain/Loss detection, and Account Revaluation.
"""

from decimal import Decimal
from django.test import TestCase
from apps.organization.models import Company, Currency
from apps.accounting.models import Account, AccountType, AccountSubtype
from apps.accounting.currency_revaluation import CurrencyRevaluationEngine

class CurrencyRevaluationTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.eur = Currency.objects.create(code="EUR", name="Euro", symbol="€", exchange_rate_to_base=Decimal('1.050000'), is_base=False)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)

        self.eur_bank = Account.objects.create(
            company=self.company,
            code="1025",
            name="EUR Operating Account",
            account_type=AccountType.ASSET,
            subtype=AccountSubtype.CASH_BANK,
            currency=self.eur,
            balance_debit=Decimal('10000.00')  # €10,000
        )

    def test_unrealized_fx_gain_on_asset(self):
        # Booked at 1.05 -> $10,500. Spot rate climbs to 1.10 -> $11,000 -> Gain = +$500
        booked_val, current_val, status = CurrencyRevaluationEngine.calculate_unrealized_fx_variance(
            original_amount_foreign=Decimal('10000.00'),
            booked_exchange_rate=Decimal('1.05'),
            current_spot_rate=Decimal('1.10'),
            is_asset=True
        )
        self.assertEqual(booked_val, Decimal('10500.00'))
        self.assertEqual(current_val, Decimal('11000.00'))
        self.assertEqual(status, 'GAIN')

    def test_revalue_foreign_accounts_service(self):
        res = CurrencyRevaluationEngine.revalue_foreign_accounts(
            company=self.company,
            foreign_currency=self.eur,
            current_spot_rate=Decimal('1.10')
        )
        self.assertEqual(res['total_fx_adjustment'], Decimal('500.00'))
        self.assertTrue(res['is_net_gain'])
