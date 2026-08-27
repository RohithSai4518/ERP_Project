import calendar
from datetime import date, timedelta
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import Company, Branch, Department, FiscalYear, AccountingPeriod, TaxConfiguration, CurrencyConfiguration

class OrganizationService:
    """
    Business logic for organization structures, multi-currency conversion, and fiscal period lifecycles.
    """

    @classmethod
    def get_default_company(cls) -> Company:
        """Returns the primary active company, creating default if nonexistent."""
        company = Company.objects.filter(is_active=True).first()
        if not company:
            currency, _ = CurrencyConfiguration.objects.get_or_create(
                code='USD',
                defaults={'name': 'US Dollar', 'symbol': '$', 'is_base_currency': True, 'exchange_rate_to_base': Decimal('1.000000')}
            )
            company = Company.objects.create(
                name='Nexus Enterprise Global Corp',
                legal_name='Nexus Enterprise Global Corporation LLC',
                code='NEXUS-HQ',
                registration_number='REG-2026-998811',
                tax_identifier='US-EIN-987654321',
                email='info@nexus-corp.local',
                phone='+1 (555) 019-2834',
                currency=currency,
                address_line_1='100 Enterprise Way, Suite 500',
                city='San Francisco',
                state_province='California',
                postal_code='94105',
                country='United States'
            )
            # Create Default Branch
            Branch.objects.get_or_create(
                company=company,
                code='HQ-SF',
                defaults={
                    'name': 'Corporate Headquarters',
                    'is_headquarters': True,
                    'city': 'San Francisco',
                    'state': 'California',
                    'address': '100 Enterprise Way, Suite 500'
                }
            )
        return company

    @classmethod
    @transaction.atomic
    def create_fiscal_year_with_periods(cls, company: Company, name: str, code: str, start_date: date, end_date: date, is_current: bool = False) -> FiscalYear:
        """
        Creates a fiscal year and automatically generates all 12 monthly accounting sub-periods.
        """
        fy = FiscalYear.objects.create(
            company=company,
            name=name,
            code=code,
            start_date=start_date,
            end_date=end_date,
            is_current=is_current
        )

        curr_start = start_date
        period_idx = 1

        while curr_start <= end_date and period_idx <= 12:
            # End of current month
            year = curr_start.year
            month = curr_start.month
            _, last_day = calendar.monthrange(year, month)
            curr_end = min(date(year, month, last_day), end_date)

            AccountingPeriod.objects.create(
                fiscal_year=fy,
                period_number=period_idx,
                name=f"{calendar.month_name[month]} {year}",
                start_date=curr_start,
                end_date=curr_end,
                is_closed=False
            )

            # Advance to first day of next month
            if month == 12:
                curr_start = date(year + 1, 1, 1)
            else:
                curr_start = date(year, month + 1, 1)
            period_idx += 1

        return fy

    @classmethod
    def calculate_tax(cls, amount: Decimal, tax_config: TaxConfiguration) -> tuple[Decimal, Decimal]:
        """
        Calculates tax amount and total.
        Returns: (tax_amount, total_including_tax)
        """
        if not tax_config or not tax_config.is_active:
            return Decimal('0.00'), amount

        rate = tax_config.rate_percent / Decimal('100.0')

        if tax_config.is_inclusive:
            # Price includes tax: base = amount / (1 + rate)
            base_amount = amount / (Decimal('1.0') + rate)
            tax_amount = amount - base_amount
            total = amount
        else:
            # Tax added to amount
            tax_amount = amount * rate
            total = amount + tax_amount

        return tax_amount.quantize(Decimal('0.01')), total.quantize(Decimal('0.01'))

    @classmethod
    def convert_currency(cls, amount: Decimal, from_currency_code: str, to_currency_code: str) -> Decimal:
        """Converts an amount from one currency to another using exchange rates to base currency."""
        if from_currency_code == to_currency_code:
            return amount

        from_curr = CurrencyConfiguration.objects.get(code=from_currency_code)
        to_curr = CurrencyConfiguration.objects.get(code=to_currency_code)

        # Convert to base currency first: amount / from_rate
        amount_in_base = amount / from_curr.exchange_rate_to_base
        # Convert from base to target currency: amount_in_base * to_rate
        converted = amount_in_base * to_curr.exchange_rate_to_base
        return converted.quantize(Decimal('0.01'))
