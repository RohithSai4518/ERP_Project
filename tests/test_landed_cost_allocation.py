"""
Unit Tests for apps.inventory.services.landed_cost_allocation:
Tests Inbound Landed Cost Allocation by Value, Weight, and Volume.
"""

from decimal import Decimal
from django.test import TestCase
from apps.inventory.services.landed_cost_allocation import LandedCostAllocationEngine, InboundReceiptLine

class LandedCostTestCase(TestCase):
    def test_allocation_by_commercial_value(self):
        # Line 1: 10 units @ $100 = $1,000 (50% value)
        # Line 2: 10 units @ $100 = $1,000 (50% value)
        # Total freight = $400 ($200 allocated to each line -> $20/unit freight)
        lines = [
            InboundReceiptLine("L1", "SKU-A", Decimal('10.00'), Decimal('100.00')),
            InboundReceiptLine("L2", "SKU-B", Decimal('10.00'), Decimal('100.00')),
        ]

        res = LandedCostAllocationEngine.allocate_landed_costs(lines, total_freight_and_duties=Decimal('400.00'), allocation_method='VALUE')
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]['allocated_freight_duty'], Decimal('200.00'))
        self.assertEqual(res[0]['freight_duty_per_unit'], Decimal('20.00'))
        self.assertEqual(res[0]['final_landed_unit_cost'], Decimal('120.00'))
        self.assertEqual(res[0]['final_landed_total_value'], Decimal('1200.00'))
