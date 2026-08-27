"""
Nexus ERP - Comprehensive HR Analytics & Workforce Intelligence Engine
Computes headcount trends, attrition rates, salary band analysis,
diversity metrics, and time-to-fill recruitment funnel analytics.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum
import datetime

ZERO = Decimal('0.00')
TWO = Decimal('0.01')


class EmploymentStatus(str, Enum):
    ACTIVE = 'active'
    ON_LEAVE = 'on_leave'
    TERMINATED = 'terminated'
    PROBATION = 'probation'


class AttritionType(str, Enum):
    VOLUNTARY = 'voluntary'       # Resignation
    INVOLUNTARY = 'involuntary'   # Termination, layoff, performance exit
    RETIREMENT = 'retirement'
    END_OF_CONTRACT = 'end_of_contract'


@dataclass
class EmployeeSnapshot:
    """Denormalized point-in-time employee record for analytics."""
    employee_id: str
    department_code: str
    job_grade: int             # 1-15 salary grade
    hire_date: datetime.date
    status: EmploymentStatus
    gross_salary: Decimal
    gender: str
    country: str
    is_manager: bool = False


@dataclass
class TerminationRecord:
    """Records an employee departure event."""
    employee_id: str
    department_code: str
    termination_date: datetime.date
    attrition_type: AttritionType
    tenure_months: int
    exit_interview_completed: bool = False
    voluntary_reason: str = ''


@dataclass
class HeadcountReport:
    """Monthly headcount movement snapshot."""
    period: str
    opening_headcount: int
    new_hires: int
    terminations: int
    closing_headcount: int
    net_change: int
    growth_rate_pct: Decimal


@dataclass
class AttritionReport:
    """Attrition analysis for a given period."""
    period_label: str
    average_headcount: Decimal
    total_terminations: int
    voluntary_terminations: int
    involuntary_terminations: int
    attrition_rate_pct: Decimal
    voluntary_rate_pct: Decimal
    regrettable_rate_pct: Decimal
    average_tenure_months: Decimal
    department_breakdown: Dict[str, Decimal] = field(default_factory=dict)


@dataclass
class SalaryBandAnalysis:
    """Salary band distribution and compression analysis."""
    grade: int
    employee_count: int
    min_salary: Decimal
    max_salary: Decimal
    median_salary: Decimal
    average_salary: Decimal
    band_minimum: Decimal
    band_maximum: Decimal
    compa_ratio: Decimal     # Actual salary / Band midpoint
    range_penetration: Decimal  # Position within band (0=min, 1=max)
    employees_below_band: int
    employees_above_band: int


class HeadcountAnalyticsEngine:
    """
    Tracks workforce headcount movement, growth rates, and
    organizational capacity across departments and reporting periods.
    """

    @staticmethod
    def compute_headcount_report(
        opening_headcount: int,
        new_hires: int,
        terminations: int,
        period: str
    ) -> HeadcountReport:
        """Generate a monthly headcount waterfall report."""
        closing = opening_headcount + new_hires - terminations
        net_change = new_hires - terminations
        growth_rate = (
            (Decimal(str(net_change)) / Decimal(str(opening_headcount))) * Decimal('100')
            if opening_headcount > 0 else ZERO
        ).quantize(TWO, ROUND_HALF_UP)

        return HeadcountReport(
            period=period,
            opening_headcount=opening_headcount,
            new_hires=new_hires,
            terminations=terminations,
            closing_headcount=closing,
            net_change=net_change,
            growth_rate_pct=growth_rate
        )

    @staticmethod
    def department_headcount_distribution(
        employees: List[EmployeeSnapshot]
    ) -> Dict[str, int]:
        """Count active employees by department."""
        distribution: Dict[str, int] = {}
        for emp in employees:
            if emp.status == EmploymentStatus.ACTIVE:
                distribution[emp.department_code] = distribution.get(emp.department_code, 0) + 1
        return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))

    @staticmethod
    def manager_to_ic_ratio(employees: List[EmployeeSnapshot]) -> Decimal:
        """
        Compute Manager-to-Individual Contributor ratio.
        Industry benchmark: 1:8 to 1:12 for engineering, 1:5 to 1:8 for sales.
        """
        active = [e for e in employees if e.status == EmploymentStatus.ACTIVE]
        managers = sum(1 for e in active if e.is_manager)
        ics = len(active) - managers
        if managers == 0:
            return ZERO
        return (Decimal(str(ics)) / Decimal(str(managers))).quantize(TWO, ROUND_HALF_UP)


class AttritionAnalyticsEngine:
    """
    Computes workforce attrition and retention metrics including:
    - Overall and voluntary attrition rates
    - Regrettable vs non-regrettable departure tracking
    - Department-level attrition breakdown
    - Average tenure analysis
    """

    @staticmethod
    def calculate_attrition_rate(
        total_terminations: int,
        average_headcount: Decimal
    ) -> Decimal:
        """
        Annualized Attrition Rate = (Total Terminations / Average Headcount) × 100
        Industry average: 10-15% for tech firms (above 20% signals retention risk).
        """
        if average_headcount == ZERO:
            return ZERO
        return (
            (Decimal(str(total_terminations)) / average_headcount) * Decimal('100')
        ).quantize(TWO, ROUND_HALF_UP)

    @staticmethod
    def generate_attrition_report(
        period_label: str,
        terminations: List[TerminationRecord],
        opening_headcount: int,
        closing_headcount: int
    ) -> AttritionReport:
        """
        Generate comprehensive attrition report for a period.
        Computes overall, voluntary, involuntary, and regrettable attrition rates.
        """
        avg_headcount = Decimal(str((opening_headcount + closing_headcount) / 2))
        total_terms = len(terminations)
        voluntary_terms = sum(1 for t in terminations if t.attrition_type == AttritionType.VOLUNTARY)
        involuntary_terms = total_terms - voluntary_terms

        # Regrettable = voluntary exits with >12 months tenure (losing experienced staff)
        regrettable = sum(
            1 for t in terminations
            if t.attrition_type == AttritionType.VOLUNTARY and t.tenure_months >= 12
        )

        overall_rate = AttritionAnalyticsEngine.calculate_attrition_rate(total_terms, avg_headcount)
        voluntary_rate = AttritionAnalyticsEngine.calculate_attrition_rate(voluntary_terms, avg_headcount)
        regrettable_rate = AttritionAnalyticsEngine.calculate_attrition_rate(regrettable, avg_headcount)

        avg_tenure = (
            Decimal(str(sum(t.tenure_months for t in terminations) / total_terms))
            if total_terms > 0 else ZERO
        ).quantize(TWO, ROUND_HALF_UP)

        # Department breakdown
        dept_terms: Dict[str, int] = {}
        for t in terminations:
            dept_terms[t.department_code] = dept_terms.get(t.department_code, 0) + 1

        dept_rates = {
            dept: AttritionAnalyticsEngine.calculate_attrition_rate(count, avg_headcount)
            for dept, count in dept_terms.items()
        }

        return AttritionReport(
            period_label=period_label,
            average_headcount=avg_headcount,
            total_terminations=total_terms,
            voluntary_terminations=voluntary_terms,
            involuntary_terminations=involuntary_terms,
            attrition_rate_pct=overall_rate,
            voluntary_rate_pct=voluntary_rate,
            regrettable_rate_pct=regrettable_rate,
            average_tenure_months=avg_tenure,
            department_breakdown=dept_rates
        )


class SalaryBandEngine:
    """
    Salary equity and compression analysis against defined pay bands.
    Computes compa-ratio, range penetration, and identifies outliers.
    """

    # Standard salary bands by grade (min, midpoint, max)
    SALARY_BANDS: Dict[int, tuple] = {
        1:  (Decimal('35000'),  Decimal('42000'),  Decimal('50000')),
        2:  (Decimal('45000'),  Decimal('55000'),  Decimal('65000')),
        3:  (Decimal('55000'),  Decimal('67500'),  Decimal('80000')),
        4:  (Decimal('65000'),  Decimal('80000'),  Decimal('95000')),
        5:  (Decimal('75000'),  Decimal('92500'),  Decimal('110000')),
        6:  (Decimal('90000'),  Decimal('112500'), Decimal('135000')),
        7:  (Decimal('110000'), Decimal('137500'), Decimal('165000')),
        8:  (Decimal('130000'), Decimal('162500'), Decimal('195000')),
        9:  (Decimal('155000'), Decimal('192500'), Decimal('230000')),
        10: (Decimal('185000'), Decimal('230000'), Decimal('275000')),
        11: (Decimal('210000'), Decimal('262500'), Decimal('315000')),
        12: (Decimal('240000'), Decimal('300000'), Decimal('360000')),
        13: (Decimal('280000'), Decimal('350000'), Decimal('420000')),
        14: (Decimal('330000'), Decimal('412500'), Decimal('495000')),
        15: (Decimal('400000'), Decimal('500000'), Decimal('600000')),
    }

    @staticmethod
    def analyze_salary_band(
        grade: int,
        employees: List[EmployeeSnapshot]
    ) -> SalaryBandAnalysis:
        """
        Analyze salary distribution for a specific grade band.
        Identifies compa-ratio, range penetration, and outlier employees.
        """
        grade_employees = [e for e in employees if e.job_grade == grade and e.status == EmploymentStatus.ACTIVE]
        band = SalaryBandEngine.SALARY_BANDS.get(grade, (ZERO, ZERO, ZERO))
        band_min, band_mid, band_max = band
        count = len(grade_employees)

        if count == 0:
            return SalaryBandAnalysis(
                grade=grade, employee_count=0, min_salary=ZERO, max_salary=ZERO,
                median_salary=ZERO, average_salary=ZERO, band_minimum=band_min,
                band_maximum=band_max, compa_ratio=ZERO, range_penetration=ZERO,
                employees_below_band=0, employees_above_band=0
            )

        salaries = sorted([e.gross_salary for e in grade_employees])
        total_salary = sum(salaries)
        avg_salary = (total_salary / Decimal(str(count))).quantize(TWO, ROUND_HALF_UP)
        mid_idx = count // 2
        median_salary = salaries[mid_idx] if count % 2 else (salaries[mid_idx - 1] + salaries[mid_idx]) / 2

        # Compa-ratio = Average Salary / Band Midpoint
        compa = (avg_salary / band_mid).quantize(Decimal('0.001'), ROUND_HALF_UP) if band_mid > ZERO else ZERO

        # Range penetration = (Average - Band Min) / (Band Max - Band Min)
        band_range = band_max - band_min
        penetration = ((avg_salary - band_min) / band_range).quantize(Decimal('0.001'), ROUND_HALF_UP) if band_range > ZERO else ZERO

        below = sum(1 for e in grade_employees if e.gross_salary < band_min)
        above = sum(1 for e in grade_employees if e.gross_salary > band_max)

        return SalaryBandAnalysis(
            grade=grade,
            employee_count=count,
            min_salary=salaries[0],
            max_salary=salaries[-1],
            median_salary=median_salary,
            average_salary=avg_salary,
            band_minimum=band_min,
            band_maximum=band_max,
            compa_ratio=compa,
            range_penetration=penetration,
            employees_below_band=below,
            employees_above_band=above
        )

    @staticmethod
    def full_band_equity_report(employees: List[EmployeeSnapshot]) -> List[SalaryBandAnalysis]:
        """Generate full salary band analysis across all active grades."""
        active_grades = sorted(set(e.job_grade for e in employees if e.status == EmploymentStatus.ACTIVE))
        return [SalaryBandEngine.analyze_salary_band(g, employees) for g in active_grades]


class DiversityInclusionEngine:
    """
    Computes diversity, equity & inclusion (DEI) workforce metrics.
    Tracks gender representation, pay equity gaps, and leadership diversity.
    """

    @staticmethod
    def gender_distribution(employees: List[EmployeeSnapshot]) -> Dict[str, Dict]:
        """Compute gender breakdown by count, percentage, and average salary."""
        active = [e for e in employees if e.status == EmploymentStatus.ACTIVE]
        total = len(active)
        breakdown: Dict[str, list] = {}

        for emp in active:
            if emp.gender not in breakdown:
                breakdown[emp.gender] = []
            breakdown[emp.gender].append(emp.gross_salary)

        result = {}
        for gender, salaries in breakdown.items():
            count = len(salaries)
            avg_sal = (sum(salaries) / Decimal(str(count))).quantize(TWO, ROUND_HALF_UP) if count else ZERO
            result[gender] = {
                'count': count,
                'percentage': round(count / total * 100, 1) if total > 0 else 0,
                'average_salary': avg_sal
            }

        return result

    @staticmethod
    def gender_pay_gap(employees: List[EmployeeSnapshot]) -> Decimal:
        """
        Unadjusted Gender Pay Gap = (Male Avg Salary - Female Avg Salary) / Male Avg Salary × 100
        Industry benchmark: below 5% is considered equitable.
        """
        active = [e for e in employees if e.status == EmploymentStatus.ACTIVE]
        male_salaries = [e.gross_salary for e in active if e.gender.upper() in ('M', 'MALE')]
        female_salaries = [e.gross_salary for e in active if e.gender.upper() in ('F', 'FEMALE')]

        if not male_salaries or not female_salaries:
            return ZERO

        male_avg = sum(male_salaries) / Decimal(str(len(male_salaries)))
        female_avg = sum(female_salaries) / Decimal(str(len(female_salaries)))

        gap_pct = ((male_avg - female_avg) / male_avg * Decimal('100')).quantize(TWO, ROUND_HALF_UP)
        return gap_pct
