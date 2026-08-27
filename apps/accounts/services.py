from datetime import timedelta
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.db import models
from .models import User, UserRole, RolePermission, ERPModule, LoginHistory, UserSession

class RoleService:
    """
    Manages creation and synchronization of standard ERP roles and granular permission matrices.
    """
    
    SYSTEM_ROLES_CONFIG = {
        UserRole.ROLE_SUPER_ADMIN: {
            'name': 'Super Administrator',
            'desc': 'Unrestricted master access to all ERP modules, configuration, and audit logs',
            'all_perms': True,
        },
        UserRole.ROLE_ADMIN: {
            'name': 'Administrator',
            'desc': 'Operational administrator with full management across business apps and users',
            'modules': {
                ERPModule.ORGANIZATION: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.EMPLOYEES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.ATTENDANCE: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.LEAVE: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.PAYROLL: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.CRM: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PRODUCTS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.INVENTORY: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PROCUREMENT: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.SALES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.ACCOUNTING: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.PROJECTS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.ASSETS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.EXPENSES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.SUPPORT: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.NOTIFICATIONS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.REPORTS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.AUDIT: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
                ERPModule.SYSTEM: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
            }
        },
        UserRole.ROLE_HR_MANAGER: {
            'name': 'HR Manager',
            'desc': 'Manages employee directory, attendance, leaves, payroll processing, and HR reports',
            'modules': {
                ERPModule.ORGANIZATION: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
                ERPModule.EMPLOYEES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.ATTENDANCE: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.LEAVE: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PAYROLL: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.EXPENSES: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.REPORTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
                ERPModule.NOTIFICATIONS: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': False},
            }
        },
        UserRole.ROLE_FINANCE_MANAGER: {
            'name': 'Finance Manager',
            'desc': 'Complete control over financial ledger, journal entries, AR/AP, and fiscal reporting',
            'modules': {
                ERPModule.ACCOUNTING: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PAYROLL: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.EXPENSES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.SALES: {'view': True, 'create': False, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.PROCUREMENT: {'view': True, 'create': False, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.ASSETS: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.REPORTS: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
            }
        },
        UserRole.ROLE_ACCOUNTANT: {
            'name': 'Accountant',
            'desc': 'Handles day-to-day journal entries, invoice reconciliation, and expense tracking',
            'modules': {
                ERPModule.ACCOUNTING: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.SALES: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.PROCUREMENT: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.EXPENSES: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.REPORTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
            }
        },
        UserRole.ROLE_SALES_MANAGER: {
            'name': 'Sales Manager',
            'desc': 'Oversees CRM pipeline, lead conversion, quotations, orders, and sales targets',
            'modules': {
                ERPModule.CRM: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.SALES: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PRODUCTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
                ERPModule.INVENTORY: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.REPORTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
            }
        },
        UserRole.ROLE_SALES_EXECUTIVE: {
            'name': 'Sales Executive',
            'desc': 'Works with customer leads, issues quotations, and tracks personal deals',
            'modules': {
                ERPModule.CRM: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': False},
                ERPModule.SALES: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': False},
                ERPModule.PRODUCTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
            }
        },
        UserRole.ROLE_PURCHASE_MANAGER: {
            'name': 'Purchase Manager',
            'desc': 'Manages suppliers, purchase requisitions, purchase orders, and goods receipts',
            'modules': {
                ERPModule.PROCUREMENT: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PRODUCTS: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.INVENTORY: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': True, 'export': True},
                ERPModule.REPORTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
            }
        },
        UserRole.ROLE_INVENTORY_MANAGER: {
            'name': 'Inventory Manager',
            'desc': 'Controls multi-warehouse stock, movements, transfers, adjustments, and reorder levels',
            'modules': {
                ERPModule.INVENTORY: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PRODUCTS: {'view': True, 'create': True, 'edit': True, 'delete': True, 'approve': True, 'export': True},
                ERPModule.PROCUREMENT: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.REPORTS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': True},
            }
        },
        UserRole.ROLE_SUPPORT_USER: {
            'name': 'Support User',
            'desc': 'Handles customer support tickets, issue resolution, and knowledge base tracking',
            'modules': {
                ERPModule.SUPPORT: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': True},
                ERPModule.CRM: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
            }
        },
        UserRole.ROLE_EMPLOYEE: {
            'name': 'Employee (Standard)',
            'desc': 'Self-service portal access for attendance, leave requests, timesheets, and payslips',
            'modules': {
                ERPModule.ATTENDANCE: {'view': True, 'create': True, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.LEAVE: {'view': True, 'create': True, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.PAYROLL: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.PROJECTS: {'view': True, 'create': True, 'edit': True, 'delete': False, 'approve': False, 'export': False},
                ERPModule.EXPENSES: {'view': True, 'create': True, 'edit': False, 'delete': False, 'approve': False, 'export': False},
                ERPModule.NOTIFICATIONS: {'view': True, 'create': False, 'edit': False, 'delete': False, 'approve': False, 'export': False},
            }
        }
    }

    @classmethod
    def setup_default_roles(cls):
        """Initializes all standard system roles and creates their permission matrix."""
        for code, config in cls.SYSTEM_ROLES_CONFIG.items():
            role, _ = UserRole.objects.get_or_create(
                code=code,
                defaults={
                    'name': config['name'],
                    'description': config['desc'],
                    'is_system': True,
                    'is_active': True,
                }
            )

            # Assign permissions across modules
            if config.get('all_perms'):
                for module in ERPModule.values:
                    RolePermission.objects.update_or_create(
                        role=role,
                        module=module,
                        defaults={
                            'can_view': True,
                            'can_create': True,
                            'can_edit': True,
                            'can_delete': True,
                            'can_approve': True,
                            'can_export': True,
                        }
                    )
            elif 'modules' in config:
                for module, perms in config['modules'].items():
                    RolePermission.objects.update_or_create(
                        role=role,
                        module=module,
                        defaults={
                            'can_view': perms.get('view', False),
                            'can_create': perms.get('create', False),
                            'can_edit': perms.get('edit', False),
                            'can_delete': perms.get('delete', False),
                            'can_approve': perms.get('approve', False),
                            'can_export': perms.get('export', False),
                        }
                    )

class AuthService:
    """Enterprise authentication and session management service."""

    @staticmethod
    def get_client_ip(request: HttpRequest) -> str:
        """Extracts remote IP address considering reverse proxies."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
        return ip

    @classmethod
    def authenticate_user(cls, request: HttpRequest, username: str, password: str):
        """Authenticates user, checks lockouts, and records detailed login history."""
        ip = cls.get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]

        # Find user
        user = User.objects.filter(models.Q(username=username) | models.Q(email=username)).first()

        if user:
            # Check if account is locked
            if user.is_locked:
                if user.locked_until and user.locked_until > timezone.now():
                    LoginHistory.objects.create(
                        user=user,
                        username_attempted=username,
                        ip_address=ip,
                        user_agent=user_agent,
                        is_successful=False,
                        failure_reason='Account temporarily locked due to failed attempts'
                    )
                    return None, 'Account is locked. Please try again later.'
                else:
                    # Auto-unlock
                    user.is_locked = False
                    user.failed_login_attempts = 0
                    user.save(update_fields=['is_locked', 'failed_login_attempts'])

        authenticated_user = authenticate(request, username=user.username if user else username, password=password)

        if authenticated_user:
            if not authenticated_user.is_active:
                LoginHistory.objects.create(
                    user=authenticated_user,
                    username_attempted=username,
                    ip_address=ip,
                    user_agent=user_agent,
                    is_successful=False,
                    failure_reason='Account is inactive'
                )
                return None, 'Account is inactive. Contact your administrator.'

            # Reset failed attempts
            authenticated_user.failed_login_attempts = 0
            authenticated_user.last_login_ip = ip
            authenticated_user.last_activity = timezone.now()
            authenticated_user.save(update_fields=['failed_login_attempts', 'last_login_ip', 'last_activity'])

            # Record success
            LoginHistory.objects.create(
                user=authenticated_user,
                username_attempted=username,
                ip_address=ip,
                user_agent=user_agent,
                is_successful=True
            )

            # Perform Django login
            login(request, authenticated_user)

            # Track session
            if request.session.session_key:
                UserSession.objects.update_or_create(
                    session_key=request.session.session_key,
                    defaults={
                        'user': authenticated_user,
                        'ip_address': ip,
                        'user_agent': user_agent,
                        'last_activity': timezone.now(),
                        'is_active': True,
                    }
                )

            return authenticated_user, None
        else:
            # Record failed login
            reason = 'Invalid credentials'
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:
                    user.is_locked = True
                    user.locked_until = timezone.now() + timedelta(minutes=15)
                    reason = 'Exceeded maximum login attempts; account locked for 15 minutes'
                user.save(update_fields=['failed_login_attempts', 'is_locked', 'locked_until'])

            LoginHistory.objects.create(
                user=user,
                username_attempted=username,
                ip_address=ip,
                user_agent=user_agent,
                is_successful=False,
                failure_reason=reason
            )
            return None, 'Invalid username or password.'

    @classmethod
    def logout_user(cls, request: HttpRequest):
        """Logs out user and deactivates active session record."""
        if request.session.session_key:
            UserSession.objects.filter(session_key=request.session.session_key).update(is_active=False)
        logout(request)
