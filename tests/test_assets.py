"""
Unit Tests for apps.assets:
Fixed Asset Registry, Straight-Line & Declining-Balance Depreciation, Custody Assignments.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.organization.models import Company, Branch, Department, Currency
from apps.employees.models import JobPosition, Employee
from apps.assets.models import AssetCategory, DepreciationMethod, Asset, AssetAssignment, AssetMaintenance
from apps.assets.services import AssetService

class AssetsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.company = Company.objects.create(name="Nexus Enterprise Corp", base_currency=self.usd)
        self.branch = Branch.objects.create(company=self.company, name="HQ", code="BR-01", city="NY", country="USA")
        self.dept = Department.objects.create(company=self.company, name="IT", code="DEP-IT")
        self.pos = JobPosition.objects.create(title="Tech", code="POS-TECH", department=self.dept)
        self.user = User.objects.create_user(username="asset_user", email="user@nexus.internal")

        self.employee = Employee.objects.create(
            user=self.user,
            employee_number="EMP-060",
            first_name="Grace",
            last_name="Hopper",
            email="user@nexus.internal",
            gender="Female",
            date_of_birth=datetime.date(1985, 12, 9),
            hire_date=datetime.date(2020, 1, 1),
            branch=self.branch,
            department=self.dept,
            job_position=self.pos,
            status="active"
        )

        self.cat_sl = AssetCategory.objects.create(
            name="Laptops",
            code="CAT-LAP",
            useful_life_years=4,
            depreciation_method=DepreciationMethod.STRAIGHT_LINE
        )

        self.asset = Asset.objects.create(
            asset_code="AST-001",
            name="Developer Workstation Laptop",
            category=self.cat_sl,
            purchase_date=datetime.date(2024, 1, 1),
            purchase_cost=Decimal('4000.00'),
            salvage_value=Decimal('400.00'),
            current_book_value=Decimal('4000.00'),
            status="in_storage"
        )

    def test_straight_line_depreciation_schedule(self):
        schedules = AssetService.calculate_depreciation_schedule(self.asset)
        self.assertEqual(len(schedules), 4) # 4 years
        
        # Annual depreciation = (4000 - 400) / 4 = $900 per year
        self.assertEqual(schedules[0]['depreciation_amount'], Decimal('900.00'))
        self.assertEqual(schedules[0]['end_value'], Decimal('3100.00'))
        self.assertEqual(schedules[3]['end_value'], Decimal('400.00')) # Salvage value at end

    def test_employee_asset_custody_assignment_and_return(self):
        # Assign to Grace Hopper
        AssetService.assign_asset(self.asset, self.employee, condition="Brand New")
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, "assigned")
        self.assertEqual(self.asset.assigned_to, self.employee)

        # Return to Storage
        AssetService.return_asset(self.asset, condition="Good Used Condition")
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, "in_storage")
        self.assertIsNone(self.asset.assigned_to)
