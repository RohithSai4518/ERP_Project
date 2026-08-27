"""
Payroll Calculation Engine
Computes employee salaries with earnings, deductions, and tax withholding.
Generates payslips with detailed breakdowns and GL posting.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Tuple
from datetime import date
from django.db import transaction
from django.utils import timezone

from apps.core.models import TimeStampedModel


class PayrollCalculationError(Exception):
    """Payroll calculation business logic error."""
    pass


class PayrollCalculationService:
    """
    Salary computation engine supporting fixed amounts, percentages, and conditional rules.
    Handles statutory deductions, tax calculations, and GL posting.
    """

    @staticmethod
    @transaction.atomic
    def calculate_payslip(
        employee_id: int,
        payroll_period_id: int,
        attendance_days: int = None,
        overtime_hours: int = 0,
        bonus_amount: Decimal = None,
        deduction_overrides: Dict[str, Decimal] = None,
        payroll_month: str = ''
    ) -> Dict:
        """
        Calculate complete payslip for an employee in a payroll period.
        
        Args:
            employee_id: Employee ID
            payroll_period_id: Payroll period ID (monthly, bi-weekly, etc.)
            attendance_days: Days attended (for daily wage calculations)
            overtime_hours: Extra hours worked for OT premium
            bonus_amount: One-time bonus for this period
            deduction_overrides: Dict of deduction_code -> override_amount
            payroll_month: Description of payroll month (e.g., "Jan 2026")
            
        Returns:
            Dict with complete payslip calculation details
        """
        from apps.employees.models import Employee, EmployeeSalaryAssignment
        from apps.payroll.models import PayrollPeriod, SalaryStructure, Payslip, PayslipLine
        from apps.accounting.gl_posting_service import GLPostingService
        from apps.core.services import NumberingSequenceService
        
        # Get employee and salary assignment
        employee = Employee.objects.get(id=employee_id)
        salary_assignment = EmployeeSalaryAssignment.objects.get(employee_id=employee_id)
        payroll_period = PayrollPeriod.objects.get(id=payroll_period_id)
        
        # Initialize totals
        earnings = {}
        deductions = {}
        total_earnings = Decimal('0.00')
        total_deductions = Decimal('0.00')
        tax_withholding = Decimal('0.00')
        
        # Get salary structure items
        structure_items = salary_assignment.salary_structure.items.all()
        
        # Calculate earnings
        base_salary = salary_assignment.base_monthly_salary
        
        for item in structure_items.filter(component__component_type='earning'):
            component = item.component
            
            if item.calculation_type == 'fixed':
                amount = item.rate
            elif item.calculation_type == 'percent_base':
                amount = (base_salary * item.rate / 100).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP
                )
            elif item.calculation_type == 'percent_gross':
                amount = (total_earnings * item.rate / 100).quantize(
                    Decimal('0.01'), rounding=ROUND_HALF_UP
                )
            else:
                amount = Decimal('0.00')
            
            earnings[component.code] = {
                'name': component.name,
                'amount': amount,
                'is_taxable': component.is_taxable
            }
            total_earnings += amount
        
        # Handle overtime and attendance
        if overtime_hours > 0:
            # Assume OT @ 1.5x hourly rate
            hourly_rate = (base_salary / Decimal('160')).quantize(  # 160 hours/month average
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
            ot_premium = (hourly_rate * Decimal('1.5') * overtime_hours).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
            earnings['overtime'] = {
                'name': 'Overtime Premium',
                'amount': ot_premium,
                'is_taxable': True
            }
            total_earnings += ot_premium
        
        # Handle bonus
        if bonus_amount and bonus_amount > 0:
            earnings['bonus'] = {
                'name': 'Bonus',
                'amount': bonus_amount,
                'is_taxable': True
            }
            total_earnings += bonus_amount
        
        # Calculate deductions
        gross_pay = total_earnings
        
        for item in structure_items.filter(component__component_type='deduction'):
            component = item.component
            
            # Check for manual override
            if deduction_overrides and component.code in deduction_overrides:
                amount = deduction_overrides[component.code]
            else:
                if item.calculation_type == 'fixed':
                    amount = item.rate
                elif item.calculation_type == 'percent_base':
                    amount = (base_salary * item.rate / 100).quantize(
                        Decimal('0.01'), rounding=ROUND_HALF_UP
                    )
                elif item.calculation_type == 'percent_gross':
                    amount = (gross_pay * item.rate / 100).quantize(
                        Decimal('0.01'), rounding=ROUND_HALF_UP
                    )
                else:
                    amount = Decimal('0.00')
            
            deductions[component.code] = {
                'name': component.name,
                'amount': amount,
                'is_statutory': component.is_statutory
            }
            total_deductions += amount
            
            # Track taxable income
            if not component.is_taxable:
                gross_pay -= amount
        
        # Calculate income tax (simplified: flat tax on taxable income)
        # In production, use jurisdiction-specific tax tables
        taxable_income = gross_pay
        tax_withholding = (taxable_income * Decimal('0.15')).quantize(  # 15% flat
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        total_deductions += tax_withholding
        
        deductions['income_tax'] = {
            'name': 'Income Tax Withholding',
            'amount': tax_withholding,
            'is_statutory': True
        }
        
        # Calculate net pay
        net_pay = total_earnings - total_deductions
        
        # Generate payslip
        payslip_number = NumberingSequenceService.generate_next_code('payslip')
        
        payslip = Payslip.objects.create(
            employee=employee,
            payroll_period=payroll_period,
            payslip_number=payslip_number,
            payslip_date=timezone.now().date(),
            gross_pay=total_earnings,
            total_deductions=total_deductions,
            net_pay=net_pay,
            tax_withheld=tax_withholding,
            status='draft'
        )
        
        # Create payslip lines
        payslip_lines = []
        
        # Add earnings lines
        for code, earning in earnings.items():
            line = PayslipLine.objects.create(
                payslip=payslip,
                component_code=code,
                component_name=earning['name'],
                component_type='earning',
                amount=earning['amount']
            )
            payslip_lines.append({
                'line_id': line.id,
                'code': code,
                'name': earning['name'],
                'type': 'earning',
                'amount': earning['amount']
            })
        
        # Add deduction lines
        for code, deduction in deductions.items():
            line = PayslipLine.objects.create(
                payslip=payslip,
                component_code=code,
                component_name=deduction['name'],
                component_type='deduction',
                amount=deduction['amount']
            )
            payslip_lines.append({
                'line_id': line.id,
                'code': code,
                'name': deduction['name'],
                'type': 'deduction',
                'amount': deduction['amount']
            })
        
        return {
            'payslip_id': payslip.id,
            'payslip_number': payslip_number,
            'employee_id': employee_id,
            'employee_name': f"{employee.first_name} {employee.last_name}",
            'payroll_period_id': payroll_period_id,
            'payroll_month': payroll_month,
            'earnings': earnings,
            'deductions': deductions,
            'gross_pay': total_earnings,
            'total_deductions': total_deductions,
            'tax_withheld': tax_withholding,
            'net_pay': net_pay,
            'lines': payslip_lines
        }

    @staticmethod
    @transaction.atomic
    def process_payroll_run(
        payroll_period_id: int,
        company_id: int,
        employee_ids: List[int] = None,
        notes: str = ''
    ) -> Dict:
        """
        Process complete payroll run for a period (e.g., monthly payroll).
        Generates payslips for all active employees and creates GL entry.
        
        Args:
            payroll_period_id: Payroll period ID
            company_id: Company ID
            employee_ids: Optional list of specific employees (defaults to all active)
            notes: Notes for payroll run
            
        Returns:
            Dict with payroll run summary and statistics
        """
        from apps.payroll.models import PayrollPeriod, PayrollRun
        from apps.employees.models import Employee, EmploymentStatus
        from apps.accounting.gl_posting_service import GLPostingService
        
        payroll_period = PayrollPeriod.objects.get(id=payroll_period_id)
        
        # Get employees to process
        employee_query = Employee.objects.filter(
            company_id=company_id,
            employment_status=EmploymentStatus.ACTIVE
        )
        if employee_ids:
            employee_query = employee_query.filter(id__in=employee_ids)
        
        employees = employee_query
        
        # Create payroll run record
        payroll_run = PayrollRun.objects.create(
            payroll_period=payroll_period,
            company_id=company_id,
            run_date=timezone.now().date(),
            status='processing',
            notes=notes
        )
        
        payslips = []
        total_gross = Decimal('0.00')
        total_deductions = Decimal('0.00')
        total_net = Decimal('0.00')
        
        # Calculate payslip for each employee
        for employee in employees:
            try:
                payslip_data = PayrollCalculationService.calculate_payslip(
                    employee_id=employee.id,
                    payroll_period_id=payroll_period_id
                )
                
                payslips.append(payslip_data)
                total_gross += payslip_data['gross_pay']
                total_deductions += payslip_data['total_deductions']
                total_net += payslip_data['net_pay']
                
                payroll_run.payslips.add(payslip_data['payslip_id'])
            except Exception as e:
                # Log error but continue with other employees
                print(f"Error processing payslip for {employee.id}: {str(e)}")
                continue
        
        # Create GL entry for net payroll (debit Payroll Expense, credit Bank)
        payroll_date = timezone.now().date().isoformat()
        
        try:
            GLPostingService.create_journal_entry(
                company_id=company_id,
                entry_type='payroll',
                entry_date=payroll_date,
                reference_document=f'Payroll Run {payroll_run.id}',
                notes=f'Payroll for {payroll_period}',
                lines_data=[
                    {
                        'account_id': 1,  # Payroll Expense account (should be fetched by code)
                        'debit': total_gross,
                        'credit': Decimal('0.00'),
                        'description': f'Gross Payroll - {payroll_period}'
                    },
                    {
                        'account_id': 2,  # Bank account (should be fetched by code)
                        'debit': Decimal('0.00'),
                        'credit': total_net,
                        'description': f'Payroll Disbursement - Net Pay'
                    },
                    {
                        'account_id': 3,  # Tax Payable account
                        'debit': Decimal('0.00'),
                        'credit': total_deductions,
                        'description': f'Tax and Other Deductions Payable'
                    }
                ]
            )
        except Exception as e:
            print(f"Error posting payroll GL entry: {str(e)}")
        
        # Update run status
        payroll_run.status = 'completed'
        payroll_run.total_employees = len(payslips)
        payroll_run.total_gross_pay = total_gross
        payroll_run.total_deductions = total_deductions
        payroll_run.total_net_pay = total_net
        payroll_run.save()
        
        return {
            'payroll_run_id': payroll_run.id,
            'payroll_period_id': payroll_period_id,
            'run_date': payroll_run.run_date.isoformat(),
            'status': payroll_run.status,
            'total_employees': len(payslips),
            'total_gross_pay': total_gross,
            'total_deductions': total_deductions,
            'total_net_pay': total_net,
            'payslips': payslips
        }

    @staticmethod
    def calculate_benefit_deduction(
        employee_id: int,
        benefit_code: str,
        benefit_amount: Decimal,
        is_monthly: bool = True
    ) -> Decimal:
        """
        Calculate benefit deduction impact on payroll.
        For health insurance, retirement, etc.
        
        Args:
            employee_id: Employee ID
            benefit_code: Benefit code (e.g., 'health_insurance', 'retirement_401k')
            benefit_amount: Benefit amount/premium
            is_monthly: Whether amount is monthly (vs annual)
            
        Returns:
            Decimal: Adjusted deduction amount
        """
        # In production, apply jurisdiction-specific rules
        # Some benefits are pre-tax, some are post-tax
        
        if benefit_code in ['health_insurance', 'dental_vision', 'retirement_401k']:
            # Pre-tax benefits reduce taxable income
            return benefit_amount
        else:
            # Post-tax benefits do not affect tax calculation
            return benefit_amount
