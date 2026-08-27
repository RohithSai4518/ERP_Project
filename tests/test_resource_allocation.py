"""
Unit Tests for apps.projects.resource_allocation:
Tests Employee Project Workload, Weekly Capacity Utilization, and Over-Allocation alerts.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.projects.models import ProjectCategory, Project, Task, TaskStatus, TaskPriority
from apps.projects.resource_allocation import ResourceCapacityEngine

class ResourceAllocationTestCase(TestCase):
    def setUp(self):
        self.dev = User.objects.create_user(username="dev_util", email="dev@nexus.internal")
        self.cat = ProjectCategory.objects.create(name="Web Apps")
        self.project = Project.objects.create(
            project_code="PRJ-ALLOC-01",
            name="Customer Portal",
            category=self.cat,
            project_manager=self.dev,
            budget=Decimal('50000.00'),
            status="in_progress"
        )

    def test_workload_capacity_calculation(self):
        # Assign 2 tasks totaling 50 hours (Over 40 hr capacity)
        Task.objects.create(
            project=self.project, task_code="T-1", title="Task 1",
            assigned_to=self.dev, estimated_hours=Decimal('30.00'), status=TaskStatus.TODO
        )
        Task.objects.create(
            project=self.project, task_code="T-2", title="Task 2",
            assigned_to=self.dev, estimated_hours=Decimal('20.00'), status=TaskStatus.IN_PROGRESS
        )

        res = ResourceCapacityEngine.calculate_employee_workload(self.dev)
        # 50h / 40h = 125.0%
        self.assertEqual(res['remaining_work_hours'], Decimal('50.00'))
        self.assertEqual(res['weekly_utilization_percent'], Decimal('125.00'))
        self.assertTrue(res['is_over_allocated'])
