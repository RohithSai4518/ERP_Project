"""
Unit Tests for apps.crm.territory_management:
Tests Geographic Mapping and Automated Lead Territory Assignment.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.crm.models import Lead
from apps.crm.territory_management import TerritoryRoutingEngine

class TerritoryManagementTestCase(TestCase):
    def setUp(self):
        self.rep1 = User.objects.create_user(username="rep_east", email="rep1@nexus.internal")
        self.rep2 = User.objects.create_user(username="rep_west", email="rep2@nexus.internal")

    def test_geographic_region_lookup(self):
        self.assertEqual(TerritoryRoutingEngine.determine_geographic_region("NY"), "EAST_COAST")
        self.assertEqual(TerritoryRoutingEngine.determine_geographic_region("CA"), "WEST_COAST")
        self.assertEqual(TerritoryRoutingEngine.determine_geographic_region("TX"), "CENTRAL")

    def test_auto_assign_lead(self):
        lead = Lead.objects.create(
            first_name="Hank",
            last_name="Pym",
            email="h.pym@pymtech.internal",
            estimated_value=Decimal('50000.00'),
            source="direct"
        )
        assigned = TerritoryRoutingEngine.auto_assign_lead(lead, [self.rep1, self.rep2])
        self.assertIsNotNone(assigned)
        self.assertEqual(lead.assigned_to, assigned)
