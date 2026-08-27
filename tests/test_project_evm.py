"""
Unit Tests for apps.projects.evm:
Tests Earned Value Management (EVM), Schedule Performance Index (SPI),
Cost Performance Index (CPI), and Estimate at Completion (EAC).
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.projects.models import ProjectCategory, Project
from apps.projects.evm import EarnedValueManagementEngine

class ProjectEVMTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="pm_evm", email="pm@nexus.internal")
        self.cat = ProjectCategory.objects.create(name="Infrastructure")
        self.project = Project.objects.create(
            project_code="PRJ-EVM-01",
            name="Datacenter Migration",
            category=self.cat,
            project_manager=self.user,
            budget=Decimal('200000.00'),      # BAC
            actual_cost=Decimal('80000.00'),   # AC
            progress_percent=50,               # 50% Progress -> EV = 100k
            status="in_progress"
        )

    def test_evm_metric_calculations(self):
        evm = EarnedValueManagementEngine.calculate_project_evm(self.project)
        
        # EV = 200k * 0.5 = 100k
        self.assertEqual(evm['earned_value'], Decimal('100000.00'))
        # CV = EV - AC = 100k - 80k = +20k
        self.assertEqual(evm['cost_variance'], Decimal('20000.00'))
        # CPI = 100k / 80k = 1.25
        self.assertEqual(evm['cost_performance_index'], Decimal('1.25'))
        # EAC = BAC / CPI = 200k / 1.25 = 160k
        self.assertEqual(evm['estimate_at_completion'], Decimal('160000.00'))
        # ETC = EAC - AC = 160k - 80k = 80k
        self.assertEqual(evm['estimate_to_complete'], Decimal('80000.00'))
        # Health should be Good
        self.assertEqual(evm['health_status'], 'Good / On Track')
