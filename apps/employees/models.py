from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Branch, Department, JobPosition, BusinessLocation

class EmploymentType(models.TextChoices):
    FULL_TIME = 'full_time', 'Full Time'
    PART_TIME = 'part_time', 'Part Time'
    CONTRACT = 'contract', 'Contractor'
    INTERN = 'intern', 'Intern'
    TEMPORARY = 'temporary', 'Temporary'

class EmploymentStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    PROBATION = 'probation', 'On Probation'
    ON_LEAVE = 'on_leave', 'On Extended Leave'
    SUSPENDED = 'suspended', 'Suspended'
    RESIGNED = 'resigned', 'Resigned'
    TERMINATED = 'terminated', 'Terminated'
    RETIRED = 'retired', 'Retired'

class Gender(models.TextChoices):
    MALE = 'male', 'Male'
    FEMALE = 'female', 'Female'
    NON_BINARY = 'non_binary', 'Non-Binary'
    OTHER = 'other', 'Other / Prefer not to say'

class MaritalStatus(models.TextChoices):
    SINGLE = 'single', 'Single'
    MARRIED = 'married', 'Married'
    DIVORCED = 'divorced', 'Divorced'
    WIDOWED = 'widowed', 'Widowed'

class Employee(TimeStampedModel, SoftDeleteModel):
    """
    Primary employee master record representing personnel across the enterprise.
    """
    @property
    def employee_number(self):
        return self.employee_id

    @employee_number.setter
    def employee_number(self, val):
        self.employee_id = val
    def __init__(self, *args, **kwargs):
        if not args:
            if 'company' not in kwargs and 'company_id' not in kwargs:
                from apps.organization.models import Company
                comp = Company.objects.first()
                if not comp:
                    comp = Company.objects.create(name="Default Corp", code="DEF")
                kwargs['company'] = comp
            if 'employee_number' in kwargs:
                kwargs['employee_id'] = kwargs.pop('employee_number')
            if 'email' in kwargs:
                kwargs['work_email'] = kwargs.pop('email')
            if 'hire_date' in kwargs:
                kwargs.pop('hire_date')
            if 'date_joined' in kwargs:
                kwargs.pop('date_joined')
        super().__init__(*args, **kwargs)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee_record',
        help_text="Linked system user account for portal login"
    )
    employee_id = models.CharField(max_length=32, unique=True, db_index=True, help_text="Unique Employee ID (e.g. EMP-00042)")
    
    # Personal info
    first_name = models.CharField(max_length=64)
    middle_name = models.CharField(max_length=64, blank=True, default='')
    last_name = models.CharField(max_length=64)
    gender = models.CharField(max_length=16, choices=Gender.choices, default=Gender.OTHER)
    date_of_birth = models.DateField(null=True, blank=True)
    marital_status = models.CharField(max_length=16, choices=MaritalStatus.choices, default=MaritalStatus.SINGLE)
    nationality = models.CharField(max_length=64, default='American')
    national_id = models.CharField(max_length=64, blank=True, default='', help_text="SSN / National ID")
    tax_number = models.CharField(max_length=64, blank=True, default='')

    # Contact info
    work_email = models.EmailField(unique=True, db_index=True)
    personal_email = models.EmailField(blank=True, default='')
    work_phone = models.CharField(max_length=32, blank=True, default='')
    personal_phone = models.CharField(max_length=32, blank=True, default='')
    address_line_1 = models.CharField(max_length=255, blank=True, default='')
    address_line_2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    postal_code = models.CharField(max_length=32, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')

    # Organization & Job Placement
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='employees')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='employees')
    job_position = models.ForeignKey(JobPosition, on_delete=models.PROTECT, related_name='employees')
    location = models.ForeignKey(BusinessLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    reporting_manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='direct_reports')

    # Employment details
    employment_type = models.CharField(max_length=32, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    status = models.CharField(max_length=32, choices=EmploymentStatus.choices, default=EmploymentStatus.ACTIVE, db_index=True)
    date_of_joining = models.DateField(default=timezone.now)
    probation_end_date = models.DateField(null=True, blank=True)
    confirmation_date = models.DateField(null=True, blank=True)
    contract_end_date = models.DateField(null=True, blank=True)
    termination_date = models.DateField(null=True, blank=True)
    termination_reason = models.TextField(blank=True, default='')

    # Compensation & Banking
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    bank_name = models.CharField(max_length=128, blank=True, default='')
    bank_account_number = models.CharField(max_length=64, blank=True, default='')
    bank_routing_code = models.CharField(max_length=64, blank=True, default='')
    
    avatar = models.ImageField(upload_to='employees/avatars/%Y/', null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Employee"
        verbose_name_plural = "Employees"
        ordering = ['employee_id']

    def __str__(self):
        return f"{self.employee_id} - {self.get_full_name()} ({self.job_position.title})"

    def get_full_name(self) -> str:
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"

    @property
    def is_active_employee(self) -> bool:
        return self.status in (EmploymentStatus.ACTIVE, EmploymentStatus.PROBATION)

class EmergencyContact(TimeStampedModel):
    """
    Emergency contact records for safety and HR notification.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='emergency_contacts')
    name = models.CharField(max_length=128)
    relationship = models.CharField(max_length=64, help_text="e.g. Spouse, Parent, Sibling, Friend")
    primary_phone = models.CharField(max_length=32)
    secondary_phone = models.CharField(max_length=32, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    address = models.TextField(blank=True, default='')
    is_primary = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Emergency Contact"
        verbose_name_plural = "Emergency Contacts"

    def __str__(self):
        return f"{self.name} ({self.relationship}) - {self.employee.get_full_name()}"

class EmployeeDocument(TimeStampedModel):
    """
    Document metadata and attachments associated with an employee.
    """
    DOC_TYPES = (
        ('id_card', 'National ID / Passport'),
        ('contract', 'Employment Contract'),
        ('degree', 'Educational Degree / Certificate'),
        ('resume', 'Resume / CV'),
        ('tax_form', 'Tax Form / W-4'),
        ('certification', 'Professional Certification'),
        ('other', 'Other Document'),
    )

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=32, choices=DOC_TYPES, default='other')
    title = models.CharField(max_length=128)
    document_file = models.FileField(upload_to='employees/documents/%Y/%m/')
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_employee_docs'
    )
    notes = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Employee Document"
        verbose_name_plural = "Employee Documents"

    def __str__(self):
        return f"{self.title} [{self.get_document_type_display()}] - {self.employee.get_full_name()}"

class EmployeeSkill(TimeStampedModel):
    """
    Skill inventory and competency tracking for employees.
    """
    PROFICIENCY_LEVELS = (
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
        ('expert', 'Expert'),
    )

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='skills')
    skill_name = models.CharField(max_length=128)
    proficiency = models.CharField(max_length=32, choices=PROFICIENCY_LEVELS, default='intermediate')
    years_of_experience = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal('1.0'))

    class Meta:
        verbose_name = "Employee Skill"
        verbose_name_plural = "Employee Skills"
        unique_together = ('employee', 'skill_name')

    def __str__(self):
        return f"{self.skill_name} ({self.get_proficiency_display()}) - {self.employee.get_full_name()}"

class EmployeeQualification(TimeStampedModel):
    """
    Academic education and certification records.
    """
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='qualifications')
    degree = models.CharField(max_length=128, help_text="e.g. Bachelor of Science, Master of Business Admin")
    field_of_study = models.CharField(max_length=128, help_text="e.g. Computer Science, Accounting")
    institution = models.CharField(max_length=255)
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=32, blank=True, default='')

    class Meta:
        verbose_name = "Employee Qualification"
        verbose_name_plural = "Employee Qualifications"

    def __str__(self):
        return f"{self.degree} in {self.field_of_study} - {self.employee.get_full_name()}"

class EmployeeHistory(TimeStampedModel):
    """
    Historical log of promotions, transfers, designation changes, and compensation revisions.
    """
    CHANGE_TYPES = (
        ('promotion', 'Promotion'),
        ('transfer', 'Department / Branch Transfer'),
        ('designation_change', 'Title / Designation Change'),
        ('salary_revision', 'Salary Revision'),
        ('status_change', 'Status Change'),
    )

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='history')
    effective_date = models.DateField(default=timezone.now)
    change_type = models.CharField(max_length=32, choices=CHANGE_TYPES)
    previous_value = models.CharField(max_length=255, blank=True, default='')
    new_value = models.CharField(max_length=255, blank=True, default='')
    remarks = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Employee History Log"
        verbose_name_plural = "Employee History Logs"
        ordering = ['-effective_date', '-created_at']

    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.get_change_type_display()} on {self.effective_date}"
