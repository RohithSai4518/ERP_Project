"""
Unit Tests for AR Aging & Collections Engine:
Validates aging bucket assignment, DSO computation, collection risk scoring,
portfolio-level report generation, and critical account identification.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.sales.ar_aging_engine import (
    ARAgingEngine, AgingInvoice, InvoiceStatus, CollectionRisk
)

ZERO = Decimal('0.00')
TODAY = datetime.date(2026, 8, 27)


def make_invoice(inv_num, due_days_ago, balance, status=InvoiceStatus.OVERDUE, cust='CUST-001'):
    due_date = TODAY - datetime.timedelta(days=due_days_ago)
    return AgingInvoice(
        invoice_number=inv_num,
        customer_code=cust,
        customer_name='Test Corp',
        invoice_date=due_date - datetime.timedelta(days=30),
        due_date=due_date,
        total_amount=balance,
        paid_amount=ZERO,
        status=status
    )


class ARAgingBucketTestCase(TestCase):
    def test_current_invoice_in_current_bucket(self):
        inv = AgingInvoice('INV-001', 'CUST-001', 'Alpha Corp',
                           TODAY - datetime.timedelta(days=15), TODAY + datetime.timedelta(days=15),
                           Decimal('5000.00'), ZERO, InvoiceStatus.SENT)
        profile = ARAgingEngine.compute_customer_ar_profile([inv], TODAY)
        self.assertEqual(profile.current_bucket.total_balance, Decimal('5000.00'))
        self.assertEqual(profile.bucket_1_30.total_balance, ZERO)

    def test_31_60_day_overdue_invoice(self):
        inv = make_invoice('INV-002', due_days_ago=45, balance=Decimal('8000.00'))
        profile = ARAgingEngine.compute_customer_ar_profile([inv], TODAY)
        self.assertEqual(profile.bucket_31_60.total_balance, Decimal('8000.00'))
        self.assertEqual(profile.current_bucket.total_balance, ZERO)

    def test_90_plus_critical_risk(self):
        inv = make_invoice('INV-003', due_days_ago=120, balance=Decimal('50000.00'))
        profile = ARAgingEngine.compute_customer_ar_profile([inv], TODAY)
        self.assertEqual(profile.bucket_90_plus.total_balance, Decimal('50000.00'))
        self.assertEqual(profile.collection_risk, CollectionRisk.CRITICAL)

    def test_paid_invoice_excluded(self):
        inv = make_invoice('INV-004', due_days_ago=60, balance=Decimal('10000.00'), status=InvoiceStatus.PAID)
        profile = ARAgingEngine.compute_customer_ar_profile([inv], TODAY)
        self.assertIsNone(profile)  # No open invoices = None result

    def test_mixed_aging_portfolio_report(self):
        invoices = [
            make_invoice('INV-10', due_days_ago=0, balance=Decimal('20000.00'), status=InvoiceStatus.SENT, cust='CUST-A'),
            make_invoice('INV-11', due_days_ago=15, balance=Decimal('10000.00'), cust='CUST-A'),
            make_invoice('INV-12', due_days_ago=45, balance=Decimal('15000.00'), cust='CUST-B'),
            make_invoice('INV-13', due_days_ago=100, balance=Decimal('50000.00'), cust='CUST-C'),
        ]
        report = ARAgingEngine.generate_portfolio_aging_report(
            invoices, TODAY, total_revenue_period=Decimal('500000.00'), revenue_period_days=90
        )
        self.assertEqual(report.total_ar_balance, Decimal('95000.00'))
        self.assertIn('CUST-C', report.critical_accounts)
        self.assertGreater(report.portfolio_dso, ZERO)
