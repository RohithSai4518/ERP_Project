"""
Unit Tests for apps.employees:
Employee master profiles, Job positions, Organizational hierarchy tree, Qualifications.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee, EmergencyContact, Qualification, EmploymentHistory

class EmployeesTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="Engineering", code="DEP-ENG")
        
        self.pos_lead = JobPosition.objects.create(title="Lead Architect", code="POS-ARCH", department=self.dept)
        self.pos_eng = JobPosition.objects.create(title="Senior Developer", code="POS-DEV", department=self.dept)

        self.u1 = User.objects.create_user(username="sarah", email="sarah@nexus.internal")
        self.u2 = User.objects.create_user(username="james", email="james@nexus.internal")

        self.manager = Employee.objects.create(
            user=self.u1,
            employee_number="EMP-001",
            first_name="Sarah",
            last_name="Connor",
            email="sarah@nexus.internal",
            gender="Female",
            date_of_birth=datetime.date(1985, 5, 20),
            hire_date=datetime.date(2020, 1, 15),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos_lead,
            salary=Decimal('140000.00'),
            status="active"
        )

        self.subordinate = Employee.objects.create(
            user=self.u2,
            employee_number="EMP-002",
            first_name="James",
            last_name="Bond",
            email="james@nexus.internal",
            gender="Male",
            date_of_birth=datetime.date(1990, 8, 10),
            hire_date=datetime.date(2022, 3, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos_eng,
            manager=self.manager,
            salary=Decimal('105000.00'),
            status="active"
        )

    def test_employee_profile_and_name(self):
        self.assertEqual(self.manager.get_full_name(), "Sarah Connor")
        self.assertEqual(self.subordinate.get_full_name(), "James Bond")
        self.assertEqual(self.subordinate.manager, self.manager)

    def test_direct_reports_relationship(self):
        reports = self.manager.direct_reports.all()
        self.assertEqual(reports.count(), 1)
        self.assertEqual(reports.first(), self.subordinate)

    def test_qualifications_and_contacts(self):
        q = Qualification.objects.create(
            employee=self.manager,
            institution="MIT",
            degree="M.Sc. Computer Science",
            year_completed=2008
        )
        c = EmergencyContact.objects.create(
            employee=self.manager,
            name="John Connor",
            relationship="Son",
            phone="+1 555-0199",
            is_primary=True
        )
        self.assertEqual(self.manager.qualifications.count(), 1)
        self.assertEqual(self.manager.emergency_contacts.count(), 1)
        self.assertTrue(self.manager.emergency_contacts.first().is_primary)
