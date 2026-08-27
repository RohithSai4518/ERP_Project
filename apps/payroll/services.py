from decimal import Decimal
import calendar
from datetime import date
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.employees.models import Employee, EmploymentStatus
from apps.attendance.services import AttendanceService
from apps.attendance.models import MonthlyAttendanceSummary
from .models import (
    SalaryComponent, SalaryStructure, SalaryStructureItem,
    EmployeeSalaryAssignment, PayrollPeriod, PayrollPeriodStatus,
    Payslip, PayslipItem, BonusDeductionEntry, ComponentType, CalculationType
)

class PayrollCalculationEngine:
    """
    Precision financial calculation engine for gross earnings, allowances, statutory deductions,
    unpaid absenteeism proration, progressive income tax brackets, and net compensation.
    """

    @classmethod
    def calculate_progressive_income_tax(cls, monthly_taxable_gross: Decimal) -> Decimal:
        """
        Calculates progressive monthly income tax based on standardized tiered tax brackets.
        Bracket 1: Up to $2,500/mo -> 0%
        Bracket 2: $2,500 to $5,000/mo -> 10%
        Bracket 3: $5,000 to $10,000/mo -> 15%
        Bracket 4: Above $10,000/mo -> 25%
        """
        if monthly_taxable_gross <= Decimal('2500.00'):
            return Decimal('0.00')

        tax = Decimal('0.00')

        # Tier 2: $2,500 - $5,000 (Max $2,500 taxed at 10% = $250)
        if monthly_taxable_gross > Decimal('2500.00'):
            taxable_in_tier2 = min(monthly_taxable_gross - Decimal('2500.00'), Decimal('2500.00'))
            tax += taxable_in_tier2 * Decimal('0.10')

        # Tier 3: $5,000 - $10,000 (Max $5,000 taxed at 15% = $750)
        if monthly_taxable_gross > Decimal('5000.00'):
            taxable_in_tier3 = min(monthly_taxable_gross - Decimal('5000.00'), Decimal('5000.00'))
            tax += taxable_in_tier3 * Decimal('0.15')

        # Tier 4: Above $10,000 (Taxed at 25%)
        if monthly_taxable_gross > Decimal('10000.00'):
            taxable_in_tier4 = monthly_taxable_gross - Decimal('10000.00')
            tax += taxable_in_tier4 * Decimal('0.25')

        return tax.quantize(Decimal('0.01'))

    @classmethod
    @transaction.atomic
    def compute_employee_payslip(cls, employee: Employee, period: PayrollPeriod) -> Payslip:
        """
        Calculates complete itemized payslip for an individual employee within the payroll period.
        """
        assignment = getattr(employee, 'salary_assignment', None)
        base_salary = assignment.base_monthly_salary if assignment else employee.base_salary
        if base_salary <= Decimal('0.00'):
            base_salary = Decimal('4000.00')  # Default base salary fallback

        structure = assignment.salary_structure if assignment else None

        # Fetch or generate monthly attendance summary
        att_summary = AttendanceService.generate_monthly_summary(employee, period.period_year, period.period_month)
        
        # Calculate working days and absenteeism deduction
        working_days = att_summary.total_working_days or 22
        days_present = att_summary.days_present
        days_absent = att_summary.days_absent
        days_leave = att_summary.days_leave

        # Daily rate for unexcused absenteeism deduction
        daily_rate = base_salary / Decimal(str(working_days)) if working_days > 0 else Decimal('0.00')
        unpaid_deduction = (days_absent * daily_rate).quantize(Decimal('0.01'))

        # Generate unique payslip sequence number
        payslip_num = NumberingSequenceService.generate_next_code('payslip', custom_prefix='PAY-')

        # Create Payslip record
        payslip = Payslip.objects.create(
            payroll_period=period,
            employee=employee,
            payslip_number=payslip_num,
            total_working_days=working_days,
            days_present=days_present,
            days_absent=days_absent,
            days_leave=days_leave,
            basic_salary=base_salary,
            total_allowances=Decimal('0.00'),
            gross_salary=Decimal('0.00'),
            total_deductions=Decimal('0.00'),
            income_tax=Decimal('0.00'),
            net_salary=Decimal('0.00'),
            payment_status='unpaid',
            is_published=False
        )

        total_earnings = base_salary
        total_deductions = Decimal('0.00')
        taxable_earnings = base_salary

        # Add Base Salary Item
        comp_basic, _ = SalaryComponent.objects.get_or_create(
            code='BASIC',
            defaults={'name': 'Basic Salary', 'component_type': ComponentType.EARNING, 'is_taxable': True}
        )
        PayslipItem.objects.create(
            payslip=payslip,
            component=comp_basic,
            name='Basic Salary',
            component_type=ComponentType.EARNING,
            amount=base_salary
        )

        # Process structure items if assigned
        if structure:
            for item in structure.items.select_related('component').all():
                comp = item.component
                if item.calculation_type == CalculationType.PERCENT_BASE:
                    item_amt = (base_salary * (item.rate / Decimal('100.0'))).quantize(Decimal('0.01'))
                elif item.calculation_type == CalculationType.PERCENT_GROSS:
                    item_amt = (base_salary * (item.rate / Decimal('100.0'))).quantize(Decimal('0.01'))
                else:
                    item_amt = item.rate

                PayslipItem.objects.create(
                    payslip=payslip,
                    component=comp,
                    name=comp.name,
                    component_type=comp.component_type,
                    amount=item_amt
                )

                if comp.component_type == ComponentType.EARNING:
                    total_earnings += item_amt
                    if comp.is_taxable:
                        taxable_earnings += item_amt
                else:
                    total_deductions += item_amt

        # Add Ad-hoc entries (bonuses / deductions)
        ad_hocs = BonusDeductionEntry.objects.filter(employee=employee, payroll_period=period)
        for ad_hoc in ad_hocs:
            PayslipItem.objects.create(
                payslip=payslip,
                component=ad_hoc.component,
                name=f"{ad_hoc.component.name} ({ad_hoc.remarks})" if ad_hoc.remarks else ad_hoc.component.name,
                component_type=ad_hoc.component.component_type,
                amount=ad_hoc.amount
            )
            if ad_hoc.component.component_type == ComponentType.EARNING:
                total_earnings += ad_hoc.amount
                if ad_hoc.component.is_taxable:
                    taxable_earnings += ad_hoc.amount
            else:
                total_deductions += ad_hoc.amount

        # Absenteeism Deduction Item
        if unpaid_deduction > Decimal('0.00'):
            comp_absent, _ = SalaryComponent.objects.get_or_create(
                code='ABSENT_DEDUCT',
                defaults={'name': 'Unpaid Absence Deduction', 'component_type': ComponentType.DEDUCTION, 'is_taxable': False}
            )
            PayslipItem.objects.create(
                payslip=payslip,
                component=comp_absent,
                name=f'Absence Deduction ({days_absent} days)',
                component_type=ComponentType.DEDUCTION,
                amount=unpaid_deduction
            )
            total_deductions += unpaid_deduction
            taxable_earnings = max(Decimal('0.00'), taxable_earnings - unpaid_deduction)

        # Calculate Income Tax
        income_tax = cls.calculate_progressive_income_tax(taxable_earnings)
        if income_tax > Decimal('0.00'):
            comp_tax, _ = SalaryComponent.objects.get_or_create(
                code='INCOME_TAX',
                defaults={'name': 'Income Tax (PAYE)', 'component_type': ComponentType.DEDUCTION, 'is_statutory': True}
            )
            PayslipItem.objects.create(
                payslip=payslip,
                component=comp_tax,
                name='Income Tax (Withholding)',
                component_type=ComponentType.DEDUCTION,
                amount=income_tax
            )
            total_deductions += income_tax

        gross_salary = total_earnings
        net_salary = max(Decimal('0.00'), gross_salary - total_deductions)
        allowances = max(Decimal('0.00'), total_earnings - base_salary)

        # Update payslip summary fields
        payslip.total_allowances = allowances
        payslip.gross_salary = gross_salary
        payslip.total_deductions = total_deductions
        payslip.income_tax = income_tax
        payslip.net_salary = net_salary
        payslip.save()

        return payslip

class PayrollBatchService:
    """
    Batch processor executing payroll calculations across companies, updating period statistics,
    and managing GL financial postings.
    """

    @classmethod
    @transaction.atomic
    def process_payroll_period(cls, period: PayrollPeriod, user=None) -> PayrollPeriod:
        """
        Processes payslips for all active employees for the given payroll period.
        """
        period.status = PayrollPeriodStatus.PROCESSING
        period.save(update_fields=['status'])

        # Delete existing draft payslips for this period
        period.payslips.all().delete()

        active_employees = Employee.objects.filter(
            company=period.company,
            status__in=[EmploymentStatus.ACTIVE, EmploymentStatus.PROBATION]
        ).select_related('salary_assignment', 'salary_assignment__salary_structure')

        total_gross = Decimal('0.00')
        total_deduct = Decimal('0.00')
        total_net = Decimal('0.00')
        count = 0

        for emp in active_employees:
            payslip = PayrollCalculationEngine.compute_employee_payslip(emp, period)
            total_gross += payslip.gross_salary
            total_deduct += payslip.total_deductions
            total_net += payslip.net_salary
            count += 1

        period.total_employees = count
        period.total_gross_pay = total_gross
        period.total_deductions = total_deduct
        period.total_net_pay = total_net
        period.status = PayrollPeriodStatus.APPROVED
        period.processed_by = user
        period.processed_at = timezone.now()
        period.save()

        return period

    @classmethod
    @transaction.atomic
    def disburse_payroll(cls, period: PayrollPeriod, payment_date: date = None) -> PayrollPeriod:
        """
        Disburses payroll: marks all payslips as paid and published, locks period.
        """
        pay_date = payment_date or timezone.now().date()
        period.payslips.update(payment_status='paid', is_published=True)
        period.status = PayrollPeriodStatus.PAID
        period.payment_date = pay_date
        period.save(update_fields=['status', 'payment_date', 'updated_at'])

        # Lock monthly attendance summaries
        MonthlyAttendanceSummary.objects.filter(
            year=period.period_year,
            month=period.period_month
        ).update(is_locked=True)

        return period
