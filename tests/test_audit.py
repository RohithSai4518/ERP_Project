"""
Unit Tests for apps.audit:
Security Audit Trail, Entity Mutators, JSON diffs, and Thread-local request middleware.
"""

from django.test import TestCase
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import AuditService

class AuditTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="auditor", email="audit@nexus.internal")

    def test_audit_log_recording(self):
        log = AuditService.log_action(
            actor=self.user,
            action="create",
            instance=self.user,
            changes={"status": ["inactive", "active"]},
            ip_address="127.0.0.1"
        )
        self.assertEqual(log.action, "create")
        self.assertEqual(log.actor, self.user)
        self.assertEqual(log.ip_address, "127.0.0.1")
        self.assertIn("status", log.changes)
