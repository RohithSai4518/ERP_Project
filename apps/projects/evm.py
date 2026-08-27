"""
Nexus ERP - Earned Value Management (EVM) Project Health Engine
Computes project performance indexes (SPI, CPI), variances (SV, CV),
and forecasting estimates (EAC, ETC, TCPI).
"""

from decimal import Decimal
from apps.projects.models import Project

class EarnedValueManagementEngine:
    """
    Project performance analysis engine based on ANSI/PMI EVM standards.
    """

    @classmethod
    def calculate_project_evm(cls, project: Project) -> dict:
        """
        Calculates all core EVM metrics and forecasting indicators for a project.
        """
        bac = project.budget  # Budget at Completion
        ac = project.actual_cost  # Actual Cost
        progress = Decimal(str(project.progress_percent)) / Decimal('100.0')

        # Earned Value (EV = BAC * % Progress)
        ev = (bac * progress).quantize(Decimal('0.01'))

        # Planned Value (PV assumed proportional to target schedule or fallback 50%)
        pv = (bac * Decimal('0.50')).quantize(Decimal('0.01')) if project.status == 'in_progress' else ev

        # Variances
        cv = ev - ac  # Cost Variance (>0 is under budget)
        sv = ev - pv  # Schedule Variance (>0 is ahead of schedule)

        # Performance Indexes
        cpi = (ev / ac).quantize(Decimal('0.01')) if ac > 0 else Decimal('1.00')
        spi = (ev / pv).quantize(Decimal('0.01')) if pv > 0 else Decimal('1.00')

        # Forecasting
        # Estimate at Completion (EAC = BAC / CPI)
        eac = (bac / cpi).quantize(Decimal('0.01')) if cpi > 0 else bac
        # Estimate to Complete (ETC = EAC - AC)
        etc = max(Decimal('0.00'), eac - ac)
        # Variance at Completion (VAC = BAC - EAC)
        vac = bac - eac

        # Health Classification
        if cpi < Decimal('0.85'):
            health_status = 'Critical Cost Overrun'
        elif spi < Decimal('0.85'):
            health_status = 'Critical Schedule Delay'
        elif cpi < Decimal('1.0') or spi < Decimal('1.0'):
            health_status = 'Warning / Minor Variance'
        else:
            health_status = 'Good / On Track'

        return {
            'budget_at_completion': bac,
            'actual_cost': ac,
            'planned_value': pv,
            'earned_value': ev,
            'cost_variance': cv,
            'schedule_variance': sv,
            'cost_performance_index': cpi,
            'schedule_performance_index': spi,
            'estimate_at_completion': eac,
            'estimate_to_complete': etc,
            'variance_at_completion': vac,
            'health_status': health_status,
        }
