"""
Unit Tests for apps.audit.compliance_reporter:
Tests Segregation of Duties (SoD) Conflict Detection and Toxic Role Combinations.
"""

from django.test import TestCase
from apps.accounts.models import User, Role, UserRole
from apps.audit.compliance_reporter import ComplianceAuditReporter

class ComplianceReporterTestCase(TestCase):
    def setUp(self):
        self.r_buyer = Role.objects.create(name="Purchasing Buyer", code="PURCHASING_BUYER")
        self.r_ap = Role.objects.create(name="AP Clerk", code="ACCOUNTS_PAYABLE_CLERK")
        self.user = User.objects.create_user(username="toxic_user", email="toxic@nexus.internal")

    def test_sod_conflict_detection(self):
        # Assign conflicting roles (Buyer + AP)
        UserRole.objects.create(user=self.user, role=self.r_buyer)
        UserRole.objects.create(user=self.user, role=self.r_ap)

        conflicts = ComplianceAuditReporter.analyze_segregation_of_duties()
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]['username'], "toxic_user")
        self.assertIn("High Risk", conflicts[0]['risk_description'])
