"""
Unit Tests for Project EVM and CPM Edge Cases:
Validates schedule variance calculations under varying progress milestones,
cost overruns, and multi-branch dependency graphs.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.projects.models import ProjectCategory, Project
from apps.projects.evm import EarnedValueManagementEngine
from apps.projects.gantt_engine import CriticalPathMethodEngine, ScheduleTask

class ProjectEVMCPMAlgorithmsTestCase(TestCase):
    def setUp(self):
        self.pm = User.objects.create_user(username="pm_alg", email="pm@nexus.internal")
        self.cat = ProjectCategory.objects.create(name="AI R&D")

    def test_overrun_project_evm_health(self):
        # BAC = $100k, 25% complete -> EV = $25k, but AC is $50k
        # CPI = 25k / 50k = 0.50 (Critical Cost Overrun!)
        p = Project.objects.create(
            project_code="PRJ-OVER-01", name="Overrun Initiative", category=self.cat, project_manager=self.pm,
            budget=Decimal('100000.00'), actual_cost=Decimal('50000.00'), progress_percent=25, status="in_progress"
        )
        evm = EarnedValueManagementEngine.calculate_project_evm(p)
        self.assertEqual(evm['cost_performance_index'], Decimal('0.50'))
        self.assertEqual(evm['health_status'], 'Critical Cost Overrun')
        self.assertEqual(evm['estimate_at_completion'], Decimal('200000.00')) # EAC doubles!

    def test_complex_dag_cpm_critical_path(self):
        # Directed Acyclic Graph with 5 tasks
        tasks = [
            ScheduleTask("Design", 5, []),
            ScheduleTask("Frontend", 10, ["Design"]),
            ScheduleTask("Backend", 15, ["Design"]),
            ScheduleTask("QA", 5, ["Frontend", "Backend"]),
            ScheduleTask("Deploy", 2, ["QA"]),
        ]
        cpm = CriticalPathMethodEngine.calculate_critical_path(tasks)
        # Critical path: Design (5) -> Backend (15) -> QA (5) -> Deploy (2) = 27 days
        self.assertEqual(cpm['total_project_duration_days'], 27)
        self.assertEqual(cpm['critical_path_tasks'], ["Design", "Backend", "QA", "Deploy"])
