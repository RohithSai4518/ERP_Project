import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel

class UserManager(BaseUserManager):
    """Custom user manager supporting email-based or username-based authentication."""
    
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('The Username field must be set')
        if email:
            email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(username, email, password, **extra_fields)

class UserRole(TimeStampedModel):
    """
    Role definitions for Enterprise RBAC.
    Examples: Super Admin, HR Manager, Finance Manager, Sales Manager, etc.
    """
    ROLE_SUPER_ADMIN = 'super_admin'
    ROLE_ADMIN = 'admin'
    ROLE_HR_MANAGER = 'hr_manager'
    ROLE_FINANCE_MANAGER = 'finance_manager'
    ROLE_SALES_MANAGER = 'sales_manager'
    ROLE_PURCHASE_MANAGER = 'purchase_manager'
    ROLE_INVENTORY_MANAGER = 'inventory_manager'
    ROLE_ACCOUNTANT = 'accountant'
    ROLE_SALES_EXECUTIVE = 'sales_executive'
    ROLE_EMPLOYEE = 'employee'
    ROLE_SUPPORT_USER = 'support_user'

    SYSTEM_ROLE_CHOICES = (
        (ROLE_SUPER_ADMIN, 'Super Administrator'),
        (ROLE_ADMIN, 'Administrator'),
        (ROLE_HR_MANAGER, 'HR Manager'),
        (ROLE_FINANCE_MANAGER, 'Finance Manager'),
        (ROLE_SALES_MANAGER, 'Sales Manager'),
        (ROLE_PURCHASE_MANAGER, 'Purchase Manager'),
        (ROLE_INVENTORY_MANAGER, 'Inventory Manager'),
        (ROLE_ACCOUNTANT, 'Accountant'),
        (ROLE_SALES_EXECUTIVE, 'Sales Executive'),
        (ROLE_EMPLOYEE, 'Employee'),
        (ROLE_SUPPORT_USER, 'Support User'),
    )

    code = models.CharField(max_length=64, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default='')
    is_system = models.BooleanField(default=False, help_text="System roles cannot be deleted")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "User Role"
        verbose_name_plural = "User Roles"
        ordering = ['name']

    def __str__(self):
        return self.name

class ERPModule(models.TextChoices):
    ORGANIZATION = 'organization', 'Organization'
    EMPLOYEES = 'employees', 'Employees & HR'
    ATTENDANCE = 'attendance', 'Attendance'
    LEAVE = 'leave', 'Leave Management'
    PAYROLL = 'payroll', 'Payroll'
    CRM = 'crm', 'CRM & Leads'
    PRODUCTS = 'products', 'Products & Catalog'
    INVENTORY = 'inventory', 'Inventory & Warehouses'
    PROCUREMENT = 'procurement', 'Procurement & Purchasing'
    SALES = 'sales', 'Sales & Invoicing'
    ACCOUNTING = 'accounting', 'Finance & Accounting'
    PROJECTS = 'projects', 'Project Management'
    ASSETS = 'assets', 'Asset Management'
    EXPENSES = 'expenses', 'Expense Management'
    SUPPORT = 'support', 'Support & Helpdesk'
    NOTIFICATIONS = 'notifications', 'Notifications'
    REPORTS = 'reports', 'Reports & Analytics'
    AUDIT = 'audit', 'Audit Logs'
    SYSTEM = 'system', 'System Settings & Users'

class RolePermission(TimeStampedModel):
    """
    Granular permission rule assigned to a role for a specific ERP module.
    """
    role = models.ForeignKey(UserRole, on_delete=models.CASCADE, related_name='permissions')
    module = models.CharField(max_length=32, choices=ERPModule.choices, db_index=True)
    
    can_view = models.BooleanField(default=False, help_text="Permission to view module data")
    can_create = models.BooleanField(default=False, help_text="Permission to create records")
    can_edit = models.BooleanField(default=False, help_text="Permission to edit existing records")
    can_delete = models.BooleanField(default=False, help_text="Permission to delete records")
    can_approve = models.BooleanField(default=False, help_text="Permission to approve workflows (e.g. PO, Leave, Expense)")
    can_export = models.BooleanField(default=False, help_text="Permission to export reports and CSV data")

    class Meta:
        verbose_name = "Role Permission"
        verbose_name_plural = "Role Permissions"
        unique_together = ('role', 'module')
        ordering = ['role', 'module']

    def __str__(self):
        return f"{self.role.name} - {self.get_module_display()}"

class User(AbstractUser):
    """
    Custom ERP User model supporting multi-role assignment, employee association,
    and security auditing fields.
    """
    email = models.EmailField(unique=True, db_index=True)
    phone_number = models.CharField(max_length=32, blank=True, default='')
    role = models.ForeignKey(UserRole, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    avatar = models.ImageField(upload_to='avatars/%Y/%m/', null=True, blank=True)
    
    # Preferences
    job_title = models.CharField(max_length=128, blank=True, default='')
    department_name = models.CharField(max_length=128, blank=True, default='')
    timezone = models.CharField(max_length=64, default='UTC')
    theme_preference = models.CharField(max_length=16, default='light', choices=(('light', 'Light'), ('dark', 'Dark')))
    
    # Security tracking
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    is_force_password_change = models.BooleanField(default=False)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    is_locked = models.BooleanField(default=False)
    locked_until = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ['username']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.email})"

    def has_module_permission(self, module_code: str, action: str = 'view') -> bool:
        """
        Checks granular permission for the user across the specified module and action.
        Superusers bypass checks.
        """
        if self.is_superuser:
            return True
        if not self.is_active:
            return False
        if not self.role or not self.role.is_active:
            return False
            
        try:
            perm = self.role.permissions.get(module=module_code)
            action_field = f"can_{action}"
            return getattr(perm, action_field, False)
        except RolePermission.DoesNotExist:
            return False

class UserProfile(TimeStampedModel):
    """
    Extended user profile containing personal, contact, and employment metadata.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True, default='')
    date_of_birth = models.DateField(null=True, blank=True)
    address_line_1 = models.CharField(max_length=255, blank=True, default='')
    address_line_2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    postal_code = models.CharField(max_length=32, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    
    emergency_contact_name = models.CharField(max_length=128, blank=True, default='')
    emergency_contact_phone = models.CharField(max_length=32, blank=True, default='')
    emergency_contact_relation = models.CharField(max_length=64, blank=True, default='')
    
    hire_date = models.DateField(null=True, blank=True)
    employee_id_number = models.CharField(max_length=32, blank=True, default='', db_index=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"Profile of {self.user.username}"

class LoginHistory(TimeStampedModel):
    """
    Audit record of every login attempt (successful or failed) with IP and User-Agent tracking.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='login_history')
    username_attempted = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default='')
    is_successful = models.BooleanField(default=False)
    failure_reason = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Login History"
        verbose_name_plural = "Login Histories"
        ordering = ['-created_at']

    def __str__(self):
        status = "SUCCESS" if self.is_successful else "FAILED"
        return f"[{status}] {self.username_attempted} at {self.created_at}"

class UserSession(TimeStampedModel):
    """
    Tracks active user browser sessions for concurrency monitoring and remote logout.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='active_sessions')
    session_key = models.CharField(max_length=64, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True, default='')
    last_activity = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "User Session"
        verbose_name_plural = "User Sessions"
        ordering = ['-last_activity']

    def __str__(self):
        return f"Session for {self.user.username} ({self.ip_address})"
