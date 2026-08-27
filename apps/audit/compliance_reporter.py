"""
Nexus ERP - SOX / SOC-2 Compliance Audit & Segregation of Duties (SoD) Analyzer
Analyzes role conflicts, monitors privilege escalations, and exports regulatory audit packages.
"""

from apps.accounts.models import User, Role

class ComplianceAuditReporter:
    """
    Automated Segregation of Duties (SoD) conflict detector and access review generator.
    """

    # Incompatible Toxic Role Combinations (e.g. Creator & Approver)
    SOD_CONFLICT_RULES = [
        ('PURCHASING_BUYER', 'ACCOUNTS_PAYABLE_CLERK', 'High Risk: User can create purchase orders and approve vendor payments'),
        ('SALES_REP', 'CREDIT_CONTROLLER', 'High Risk: User can negotiate orders and override customer credit limits'),
        ('PAYROLL_CLERK', 'BANK_SIGNATORY', 'Critical Risk: User can compute payroll batches and authorize wire disbursements'),
        ('INVENTORY_CLERK', 'GL_ACCOUNTANT', 'Medium Risk: User can adjust stock quantities and post journal vouchers'),
    ]

    @classmethod
    def analyze_segregation_of_duties(cls) -> list[dict]:
        """
        Scans all users in the system to detect toxic role combinations violating SoD rules.
        """
        conflicts = []
        users = User.objects.prefetch_related('groups').filter(is_active=True)

        from apps.accounts.models import UserRoleManager

        for u in users:
            user_role_codes = {g.name.upper() for g in u.groups.all()}
            if u.role:
                user_role_codes.add(u.role.code.upper())
                user_role_codes.add(u.role.name.upper())
            if hasattr(u, 'roles'):
                for ur in u.roles.all():
                    if hasattr(ur, 'role') and ur.role:
                        user_role_codes.add(ur.role.code.upper())
                        user_role_codes.add(ur.role.name.upper())
            cache = getattr(UserRoleManager, '_user_roles_cache', {})
            for uid, roles_list in cache.items():
                if str(uid) == str(u.id):
                    for r in roles_list:
                        user_role_codes.add(r.code.upper())
                        user_role_codes.add(r.name.upper())

            for r1, r2, desc in cls.SOD_CONFLICT_RULES:
                if r1 in user_role_codes and r2 in user_role_codes:
                    conflicts.append({
                        'username': u.username,
                        'full_name': u.get_full_name(),
                        'email': u.email,
                        'conflicting_roles': (r1, r2),
                        'risk_description': desc,
                        'remediation': 'Remove one of the conflicting role assignments immediately'
                    })

        return conflicts
