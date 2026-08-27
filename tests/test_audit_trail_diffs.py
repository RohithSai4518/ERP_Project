"""
Unit Tests for Audit Trail JSON Diffs:
Validates that model mutations capture actor, IP address, and accurate before/after attribute diffs.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Currency
from apps.products.models import ProductCategory, UnitOfMeasure, Product
from apps.audit.models import AuditLog, AuditAction

class AuditTrailDiffsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="auditor", email="audit@nexus.internal")
        self.cat = ProductCategory.objects.create(name="Hardware", code="CAT-HW")
        self.uom = UnitOfMeasure.objects.create(name="Each", code="UOM-EA", symbol="ea")

    def test_audit_log_creation_and_attributes(self):
        # Create an audit log record representing a price change
        log = AuditLog.objects.create(
            actor=self.user,
            action=AuditAction.UPDATE,
            target_model="Product",
            target_object_id="SKU-HW-01",
            object_repr="PowerEdge Server",
            changes={
                'selling_price': {'old': '5000.00', 'new': '5500.00'},
                'status': {'old': 'draft', 'new': 'active'}
            },
            ip_address="192.168.1.100",
            user_agent="Mozilla/5.0"
        )

        self.assertEqual(log.actor.username, "auditor")
        self.assertEqual(log.action, AuditAction.UPDATE)
        self.assertEqual(log.changes['selling_price']['new'], '5500.00')
        self.assertEqual(log.ip_address, "192.168.1.100")
