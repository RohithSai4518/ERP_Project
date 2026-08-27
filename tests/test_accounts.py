"""
Unit Tests for apps.accounts:
User model, RBAC Roles, Password Security, Login Lockouts, and Sessions.
"""

from django.test import TestCase
from apps.accounts.models import User, Role, UserRole, LoginHistory, PasswordResetToken

class AccountsTestCase(TestCase):
    def setUp(self):
        self.role = Role.objects.create(
            name="Finance Admin",
            code="FIN_ADMIN",
            description="Financial Administrator with general ledger permissions",
            is_system_role=True,
            permissions={"accounting": ["read", "write", "post", "audit"]}
        )
        self.user = User.objects.create_user(
            username="johndoe",
            email="john.doe@nexus-corp.internal",
            password="SecurePassword2026!",
            first_name="John",
            last_name="Doe"
        )
        UserRole.objects.create(user=self.user, role=self.role, is_primary=True)

    def test_user_creation_and_full_name(self):
        self.assertEqual(self.user.get_full_name(), "John Doe")
        self.assertEqual(self.user.email, "john.doe@nexus-corp.internal")
        self.assertTrue(self.user.check_password("SecurePassword2026!"))
        self.assertFalse(self.user.check_password("WrongPassword"))

    def test_user_role_assignment(self):
        user_roles = self.user.get_roles()
        self.assertEqual(len(user_roles), 1)
        self.assertEqual(user_roles[0].code, "FIN_ADMIN")
        self.assertEqual(self.user.primary_role.name, "Finance Admin")

    def test_failed_login_lockout_mechanism(self):
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertFalse(self.user.is_locked_out)

        # Simulate 5 consecutive failed login attempts
        for i in range(5):
            self.user.record_failed_login()

        self.assertEqual(self.user.failed_login_attempts, 5)
        self.assertTrue(self.user.is_locked_out)

        # Reset on successful login
        self.user.record_successful_login(ip_address="192.168.1.50")
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertFalse(self.user.is_locked_out)

    def test_login_history_audit(self):
        LoginHistory.objects.create(
            user=self.user,
            ip_address="10.0.0.1",
            user_agent="Mozilla/5.0 NexusERPClient",
            status="success"
        )
        self.assertEqual(self.user.login_history.count(), 1)
        self.assertEqual(self.user.login_history.first().status, "success")
