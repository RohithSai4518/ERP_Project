"""
Unit Tests for apps.projects:
Projects, Tasks, Kanban Statuses, Timesheet Logging, and Earned Value Management (EVM).
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.projects.models import ProjectCategory, Project, Task, TaskPriority, TaskStatus, Timesheet
from apps.projects.evm import EarnedValueManagementEngine

class ProjectsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Tech", code="DEP-TECH")
        self.pos = JobPosition.objects.create(title="Dev", code="POS-DEV", department=self.dept)

        self.u_pm = User.objects.create_user(username="pm", email="pm@nexus.internal")
        self.u_dev = User.objects.create_user(username="dev", email="dev@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.u_dev,
            employee_number="EMP-050",
            first_name="Alan",
            last_name="Turing",
            email="dev@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1990, 6, 23),
            hire_date=datetime.date(2021, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.category = ProjectCategory.objects.create(name="Core R&D")
        self.project = Project.objects.create(
            project_code="PRJ-TEST-001",
            name="Quantum Computing Simulator",
            category=self.category,
            project_manager=self.u_pm,
            budget=Decimal('100000.00'),
            actual_cost=Decimal('40000.00'),
            progress_percent=50,
            status="in_progress"
        )

    def test_task_creation_and_timesheet_cost_accumulation(self):
        task = Task.objects.create(
            project=self.project,
            task_code="TSK-001",
            title="Qubit Gate Implementation",
            assigned_to=self.u_dev,
            status=TaskStatus.TODO,
            priority=TaskPriority.HIGH,
            estimated_hours=Decimal('50.00')
        )
        self.assertEqual(task.status, TaskStatus.TODO)

        # Log 10 hours at $100/hr
        ts = Timesheet.objects.create(
            task=task,
            employee=self.employee,
            date=datetime.date(2026, 8, 10),
            hours=Decimal('10.00'),
            hourly_rate=Decimal('100.00'),
            total_cost=Decimal('1000.00'),
            description="Built Hadamard gate logic",
            is_billable=True
        )

        task.actual_hours += Decimal('10.00')
        task.status = TaskStatus.IN_PROGRESS
        task.save()

        task.refresh_from_db()
        self.assertEqual(task.actual_hours, Decimal('10.00'))
        self.assertEqual(task.status, TaskStatus.IN_PROGRESS)

    def test_earned_value_management_engine(self):
        evm = EarnedValueManagementEngine.calculate_project_evm(self.project)
        # Budget = 100k, Progress = 50% -> EV = 50k
        self.assertEqual(evm['earned_value'], Decimal('50000.00'))
        self.assertEqual(evm['actual_cost'], Decimal('40000.00'))
        # Cost Variance = 50k - 40k = +10k (Under budget)
        self.assertEqual(evm['cost_variance'], Decimal('10000.00'))
        # CPI = 50k / 40k = 1.25
        self.assertEqual(evm['cost_performance_index'], Decimal('1.25'))
        self.assertEqual(evm['health_status'], 'Good / On Track')
