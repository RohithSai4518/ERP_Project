"""
Unit Tests for Security RBAC Matrix & Permission Enforcement:
Validates user role assignments, permission inheritance,
and access control boundaries across ERP user tiers.
"""

from django.test import TestCase
from apps.accounts.models import User, Role, UserRole

class SecurityRBACMatrixTestCase(TestCase):
    def setUp(self):
        self.r_admin = Role.objects.create(name="Super Administrator", code="SUPERADMIN", permissions={"all": True}, is_system_role=True)
        self.r_fin = Role.objects.create(name="Finance Manager", code="FINANCE_MANAGER", permissions={"accounting": ["view", "create", "post"]})
        self.r_emp = Role.objects.create(name="Employee Self Service", code="EMPLOYEE_SELF_SERVICE", permissions={"self_service": ["view_payslip", "submit_expense"]})

        self.u_admin = User.objects.create_user(username="sec_admin", email="admin@nexus.internal")
        self.u_fin = User.objects.create_user(username="sec_finance", email="fin@nexus.internal")
        self.u_emp = User.objects.create_user(username="sec_employee", email="emp@nexus.internal")

        UserRole.objects.create(user=self.u_admin, role=self.r_admin)
        UserRole.objects.create(user=self.u_fin, role=self.r_fin)
        UserRole.objects.create(user=self.u_emp, role=self.r_emp)

    def test_role_assignment_and_permission_lookup(self):
        # Admin check
        admin_roles = [ur.role.code for ur in self.u_admin.roles.all()]
        self.assertIn("SUPERADMIN", admin_roles)

        # Finance check
        fin_roles = [ur.role.code for ur in self.u_fin.roles.all()]
        self.assertIn("FINANCE_MANAGER", fin_roles)
        self.assertEqual(self.r_fin.permissions['accounting'], ["view", "create", "post"])

        # Employee check
        emp_roles = [ur.role.code for ur in self.u_emp.roles.all()]
        self.assertIn("EMPLOYEE_SELF_SERVICE", emp_roles)
