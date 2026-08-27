from decimal import Decimal
from datetime import date
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.accounts.models import User, UserProfile
from apps.organization.models import Department, JobPosition, Branch
from .models import Employee, EmploymentStatus, EmployeeHistory, EmergencyContact

class EmployeeService:
    """
    Business logic and workflows for employee onboarding, transfers, promotions, and hierarchy tree.
    """

    @classmethod
    @transaction.atomic
    def create_employee(cls, data: dict, user_account: User = None) -> Employee:
        """
        Onboards a new employee with automatically generated sequential ID.
        """
        # Generate EMP-xxxx code
        if not data.get('employee_id'):
            data['employee_id'] = NumberingSequenceService.generate_next_code('employee', custom_prefix='EMP-')

        employee = Employee.objects.create(
            user=user_account,
            **data
        )

        # Sync with UserProfile if user exists
        if user_account:
            profile, _ = UserProfile.objects.get_or_create(user=user_account)
            profile.employee_id_number = employee.employee_id
            profile.hire_date = employee.date_of_joining
            profile.save()

        # Record initial status in history
        EmployeeHistory.objects.create(
            employee=employee,
            effective_date=employee.date_of_joining,
            change_type='status_change',
            previous_value='None',
            new_value=employee.status,
            remarks='Initial Employee Onboarding'
        )

        return employee

    @classmethod
    @transaction.atomic
    def promote_employee(cls, employee: Employee, new_position: JobPosition, new_salary: Decimal, effective_date: date = None, remarks: str = '') -> Employee:
        """
        Promotes an employee, updating title and compensation with audit logging.
        """
        eff_date = effective_date or timezone.now().date()
        old_pos = employee.job_position.title
        old_sal = str(employee.base_salary)

        employee.job_position = new_position
        employee.base_salary = new_salary
        employee.save(update_fields=['job_position', 'base_salary', 'updated_at'])

        EmployeeHistory.objects.create(
            employee=employee,
            effective_date=eff_date,
            change_type='promotion',
            previous_value=f"{old_pos} (${old_sal})",
            new_value=f"{new_position.title} (${new_salary})",
            remarks=remarks or f"Promoted to {new_position.title}"
        )
        return employee

    @classmethod
    @transaction.atomic
    def transfer_employee(cls, employee: Employee, new_department: Department, new_branch: Branch = None, effective_date: date = None, remarks: str = '') -> Employee:
        """
        Transfers an employee to a new department or branch.
        """
        eff_date = effective_date or timezone.now().date()
        old_dept = employee.department.name

        employee.department = new_department
        if new_branch:
            employee.branch = new_branch
        employee.save(update_fields=['department', 'branch', 'updated_at'])

        EmployeeHistory.objects.create(
            employee=employee,
            effective_date=eff_date,
            change_type='transfer',
            previous_value=old_dept,
            new_value=new_department.name,
            remarks=remarks or f"Transferred to {new_department.name}"
        )
        return employee

    @classmethod
    @transaction.atomic
    def terminate_employee(cls, employee: Employee, termination_date: date, reason: str = '') -> Employee:
        """
        Offboards an employee and deactivates linked portal user account.
        """
        employee.status = EmploymentStatus.TERMINATED
        employee.termination_date = termination_date
        employee.termination_reason = reason
        employee.save(update_fields=['status', 'termination_date', 'termination_reason', 'updated_at'])

        # Deactivate user login
        if employee.user:
            employee.user.is_active = False
            employee.user.save(update_fields=['is_active'])

        EmployeeHistory.objects.create(
            employee=employee,
            effective_date=termination_date,
            change_type='status_change',
            previous_value='Active',
            new_value=EmploymentStatus.TERMINATED,
            remarks=f"Employment Terminated: {reason}"
        )
        return employee

    @classmethod
    def get_org_chart_tree(cls, company) -> list[dict]:
        """
        Constructs a hierarchical tree of employees and their direct reports for org chart visualization.
        """
        # Top-level employees without reporting manager
        root_employees = Employee.objects.filter(
            company=company,
            status__in=[EmploymentStatus.ACTIVE, EmploymentStatus.PROBATION],
            reporting_manager__isnull=True
        ).select_related('job_position', 'department')

        def build_node(emp: Employee) -> dict:
            reports = Employee.objects.filter(
                reporting_manager=emp,
                status__in=[EmploymentStatus.ACTIVE, EmploymentStatus.PROBATION]
            ).select_related('job_position', 'department')
            return {
                'id': emp.id,
                'employee_id': emp.employee_id,
                'name': emp.get_full_name(),
                'title': emp.job_position.title,
                'department': emp.department.name,
                'email': emp.work_email,
                'children': [build_node(child) for child in reports]
            }

        return [build_node(emp) for emp in root_employees]
