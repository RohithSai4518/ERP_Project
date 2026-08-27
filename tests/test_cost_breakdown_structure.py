"""
Unit Tests for apps.projects.services.cost_breakdown_structure:
Tests Project Cost Breakdown Structure (CBS), Cost Element allocations, and variances.
"""

from decimal import Decimal
from django.test import TestCase
from apps.accounts.models import User
from apps.projects.models import ProjectCategory, Project
from apps.projects.services.cost_breakdown_structure import CostBreakdownStructureEngine

class CostBreakdownStructureTestCase(TestCase):
    def setUp(self):
        self.pm = User.objects.create_user(username="pm_cbs", email="pm_cbs@nexus.internal")
        self.cat = ProjectCategory.objects.create(name="Consulting")
        self.project = Project.objects.create(
            project_code="PRJ-CBS-01",
            name="ERP Global Rollout",
            category=self.cat,
            project_manager=self.pm,
            budget=Decimal('100000.00'),
            actual_cost=Decimal('50000.00'),
            status="in_progress"
        )

    def test_cbs_budget_decomposition(self):
        cbs = CostBreakdownStructureEngine.calculate_cbs_budget_allocation(self.project)
        self.assertEqual(cbs['project_code'], "PRJ-CBS-01")
        self.assertEqual(cbs['total_budget'], Decimal('100000.00'))

        # Direct Labor = 55% of $100k = $55,000
        labor_elem = cbs['cbs_elements']['DIRECT_LABOR']
        self.assertEqual(labor_elem['allocated_budget'], Decimal('55000.00'))
        # Actual labor = 60% of $50k = $30,000 -> Variance = $25,000 (Favorable)
        self.assertEqual(labor_elem['actual_spend'], Decimal('30000.00'))
        self.assertEqual(labor_elem['variance'], Decimal('25000.00'))
        self.assertFalse(labor_elem['is_over_budget'])
