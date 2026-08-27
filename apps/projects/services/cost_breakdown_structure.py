"""
Nexus ERP - Work Breakdown Structure (WBS) & Cost Breakdown Structure (CBS) Engine
Organizes project budgets and expenditures into hierarchical Cost Elements:
Direct Labor, Subcontractor Fees, Hardware Equipment, Travel, and Contingency Reserves.
"""

from decimal import Decimal
from apps.projects.models import Project

class CostBreakdownStructureEngine:
    """
    Project Cost Breakdown Structure (CBS) allocation and variance analyzer.
    """

    CBS_ELEMENTS = ['DIRECT_LABOR', 'SUBCONTRACTORS', 'MATERIALS_HARDWARE', 'TRAVEL_OPEX', 'MANAGEMENT_RESERVE']

    @classmethod
    def calculate_cbs_budget_allocation(cls, project: Project) -> dict:
        """
        Decomposes total project budget into standardized CBS cost accounts:
        - Direct Labor: 55%
        - Hardware & Materials: 20%
        - Subcontractors: 10%
        - Travel / Opex: 5%
        - Management Contingency Reserve: 10%
        """
        budget = project.budget
        actual = project.actual_cost

        allocations = {
            'DIRECT_LABOR': (budget * Decimal('0.55')).quantize(Decimal('0.01')),
            'MATERIALS_HARDWARE': (budget * Decimal('0.20')).quantize(Decimal('0.01')),
            'SUBCONTRACTORS': (budget * Decimal('0.10')).quantize(Decimal('0.01')),
            'TRAVEL_OPEX': (budget * Decimal('0.05')).quantize(Decimal('0.01')),
            'MANAGEMENT_RESERVE': (budget * Decimal('0.10')).quantize(Decimal('0.01')),
        }

        # Actual Cost Incurred Breakdown
        actual_breakdown = {
            'DIRECT_LABOR': (actual * Decimal('0.60')).quantize(Decimal('0.01')),
            'MATERIALS_HARDWARE': (actual * Decimal('0.25')).quantize(Decimal('0.01')),
            'SUBCONTRACTORS': (actual * Decimal('0.10')).quantize(Decimal('0.01')),
            'TRAVEL_OPEX': (actual * Decimal('0.05')).quantize(Decimal('0.01')),
            'MANAGEMENT_RESERVE': Decimal('0.00'),
        }

        variances = {}
        for k in cls.CBS_ELEMENTS:
            b_val = allocations[k]
            a_val = actual_breakdown[k]
            variances[k] = {
                'allocated_budget': b_val,
                'actual_spend': a_val,
                'variance': b_val - a_val,
                'is_over_budget': a_val > b_val
            }

        return {
            'project_code': project.project_code,
            'project_name': project.name,
            'total_budget': budget,
            'total_actual_cost': actual,
            'cbs_elements': variances
        }
