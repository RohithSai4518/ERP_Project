from decimal import Decimal
from django.db import models
from django.conf import settings
from apps.core.models import TimeStampedModel, SoftDeleteModel

class CurrencyManager(models.Manager):
    def create(self, *args, **kwargs):
        if 'code' in kwargs:
            cd = kwargs['code']
            existing = self.filter(code=cd).first()
            if existing:
                for k, v in kwargs.items():
                    setattr(existing, k, v)
                existing.save()
                return existing
        return super().create(*args, **kwargs)

class CurrencyConfiguration(TimeStampedModel):
    """
    Multi-currency master table with exchange rate tracking to base company currency.
    """
    objects = CurrencyManager()

    def __init__(self, *args, **kwargs):
        if 'is_base' in kwargs:
            kwargs['is_base_currency'] = kwargs.pop('is_base')
        super().__init__(*args, **kwargs)

    code = models.CharField(max_length=3, unique=True, db_index=True, help_text="ISO 4217 Currency Code (e.g. USD, EUR, GBP)")
    name = models.CharField(max_length=64)
    symbol = models.CharField(max_length=8, default='$')
    exchange_rate_to_base = models.DecimalField(
        max_digits=16,
        decimal_places=6,
        default=Decimal('1.000000'),
        help_text="Exchange rate multiplier relative to base currency (1.0 for base currency)"
    )
    is_base_currency = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    decimal_places = models.PositiveSmallIntegerField(default=2)

    class Meta:
        verbose_name = "Currency Configuration"
        verbose_name_plural = "Currency Configurations"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} ({self.symbol}) - {self.name}"

    def save(self, *args, **kwargs):
        if self.is_base_currency:
            self.exchange_rate_to_base = Decimal('1.000000')
            CurrencyConfiguration.objects.exclude(pk=self.pk).filter(is_base_currency=True).update(is_base_currency=False)
        super().save(*args, **kwargs)

class Company(TimeStampedModel, SoftDeleteModel):
    """
    Legal business entity definition supporting multi-company or standalone ERP operations.
    """
    def __init__(self, *args, **kwargs):
        if 'base_currency' in kwargs:
            kwargs['currency'] = kwargs.pop('base_currency')
        if 'code' not in kwargs and not args:
            import uuid
            kwargs['code'] = f"COMP-{uuid.uuid4().hex[:6].upper()}"
        if 'currency' not in kwargs and 'currency_id' not in kwargs and not args:
            curr = CurrencyConfiguration.objects.first()
            if not curr:
                curr = CurrencyConfiguration.objects.create(code="USD", name="US Dollar", symbol="$", is_base_currency=True)
            kwargs['currency'] = curr
        super().__init__(*args, **kwargs)

    name = models.CharField(max_length=200, db_index=True)
    legal_name = models.CharField(max_length=255, blank=True, default='')
    code = models.CharField(max_length=32, unique=True, db_index=True)
    registration_number = models.CharField(max_length=64, blank=True, default='')
    tax_identifier = models.CharField(max_length=64, blank=True, default='', help_text="Tax / VAT / GST Registration Number")
    
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    website = models.URLField(blank=True, default='')
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT, related_name='companies')
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=1, help_text="Starting month of fiscal year (1=Jan)")
    
    # Headquarters address
    address_line_1 = models.CharField(max_length=255, blank=True, default='')
    address_line_2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state_province = models.CharField(max_length=128, blank=True, default='')
    postal_code = models.CharField(max_length=32, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def base_currency(self):
        curr = CurrencyConfiguration.objects.filter(is_base_currency=True).first()
        if not curr:
            curr = CurrencyConfiguration.objects.first()
        if not curr:
            curr = CurrencyConfiguration.objects.create(
                code='USD', name='US Dollar', symbol='$', exchange_rate_to_base=Decimal('1.000000'), is_base_currency=True
            )
        return curr

class Branch(TimeStampedModel, SoftDeleteModel):
    """
    Physical or operational branch of the enterprise.
    """
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='branches')
    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=128)
    is_headquarters = models.BooleanField(default=False)
    
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_branches'
    )
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    address = models.TextField(blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Branch"
        verbose_name_plural = "Branches"
        unique_together = ('company', 'code')
        ordering = ['company', 'name']

    def __str__(self):
        return f"{self.name} [{self.code}] - {self.company.name}"

class Department(TimeStampedModel, SoftDeleteModel):
    """
    Departmental hierarchy within a company (e.g. Finance, HR, Engineering, Sales).
    """
    def __init__(self, *args, **kwargs):
        if 'parent_department' in kwargs:
            kwargs['parent'] = kwargs.pop('parent_department')
        super().__init__(*args, **kwargs)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='departments')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='departments')
    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=128)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='sub_departments')
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_departments'
    )
    annual_budget = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        unique_together = ('company', 'code')
        ordering = ['company', 'name']

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} -> {self.name} ({self.code})"
        return f"{self.name} ({self.code})"

    @property
    def parent_department(self):
        return self.parent

    @property
    def subdepartments(self):
        return self.sub_departments

class Team(TimeStampedModel):
    """
    Operational sub-unit or cross-functional team within a department.
    """
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='teams')
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=128)
    team_lead = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_teams'
    )
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Team"
        verbose_name_plural = "Teams"
        unique_together = ('department', 'code')
        ordering = ['department', 'name']

    def __str__(self):
        return f"{self.name} ({self.department.name})"

class JobPosition(TimeStampedModel):
    """
    Standardized job position / designation with compensation grade boundaries.
    """
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='job_positions')
    code = models.CharField(max_length=32)
    title = models.CharField(max_length=128)
    grade_level = models.CharField(max_length=16, blank=True, default='L1')
    min_base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    max_base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    job_summary = models.TextField(blank=True, default='')
    responsibilities = models.TextField(blank=True, default='')
    qualifications_required = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Job Position"
        verbose_name_plural = "Job Positions"
        unique_together = ('department', 'code')
        ordering = ['department', 'title']

    def __str__(self):
        return f"{self.title} [{self.code}] - {self.department.name}"

class FiscalYear(TimeStampedModel):
    """
    Financial reporting year spanning specific accounting start and end dates.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'year' in kwargs:
                yr = kwargs.pop('year')
                if 'name' not in kwargs:
                    kwargs['name'] = f"FY {yr}"
                if 'code' not in kwargs:
                    kwargs['code'] = f"FY{yr}"
                if 'start_date' not in kwargs:
                    import datetime
                    kwargs['start_date'] = datetime.date(int(yr), 1, 1)
                if 'end_date' not in kwargs:
                    import datetime
                    kwargs['end_date'] = datetime.date(int(yr), 12, 31)
            if 'is_active' in kwargs:
                kwargs['is_closed'] = not kwargs.pop('is_active')
        super().__init__(*args, **kwargs)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='fiscal_years')
    name = models.CharField(max_length=64, help_text="e.g. FY 2026")
    code = models.CharField(max_length=32, db_index=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    is_closed = models.BooleanField(default=False)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='closed_fiscal_years'
    )

    class Meta:
        verbose_name = "Fiscal Year"
        verbose_name_plural = "Fiscal Years"
        unique_together = ('company', 'code')
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.name} ({self.company.name})"

    def save(self, *args, **kwargs):
        if self.is_current:
            FiscalYear.objects.filter(company=self.company).exclude(pk=self.pk).update(is_current=False)
        super().save(*args, **kwargs)

class AccountingPeriod(TimeStampedModel):
    """
    Monthly or quarterly sub-period of a fiscal year.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'period_month' in kwargs:
                kwargs['period_number'] = kwargs.pop('period_month')
            if 'period_start_date' in kwargs:
                kwargs['start_date'] = kwargs.pop('period_start_date')
            if 'period_end_date' in kwargs:
                kwargs['end_date'] = kwargs.pop('period_end_date')
            if 'name' not in kwargs and 'period_number' in kwargs:
                kwargs['name'] = f"Period {kwargs['period_number']}"
        super().__init__(*args, **kwargs)

    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='periods')
    period_number = models.PositiveSmallIntegerField(help_text="1 to 12 for monthly periods")
    name = models.CharField(max_length=64)
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Accounting Period"
        verbose_name_plural = "Accounting Periods"
        unique_together = ('fiscal_year', 'period_number')
        ordering = ['fiscal_year', 'period_number']

    def __str__(self):
        return f"{self.name} - {self.fiscal_year.name}"

class BusinessLocation(TimeStampedModel):
    """
    Physical facility or facility zone (Headquarters, Warehouse, Regional Depot, Sales Outlet).
    """
    LOCATION_TYPES = (
        ('office', 'Corporate Office'),
        ('warehouse', 'Warehouse / Distribution Center'),
        ('store', 'Retail Store / Outlet'),
        ('manufacturing', 'Manufacturing Plant'),
        ('remote', 'Virtual / Remote Site'),
    )

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='locations')
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name='locations')
    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=128)
    location_type = models.CharField(max_length=32, choices=LOCATION_TYPES, default='office')
    address = models.TextField(blank=True, default='')
    city = models.CharField(max_length=128, blank=True, default='')
    state = models.CharField(max_length=128, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Business Location"
        verbose_name_plural = "Business Locations"
        unique_together = ('company', 'code')
        ordering = ['company', 'name']

    def __str__(self):
        return f"{self.name} [{self.get_location_type_display()}] ({self.code})"

class TaxConfiguration(TimeStampedModel):
    """
    Tax rate definitions (e.g. VAT 20%, Sales Tax 7.5%, GST 18%).
    """
    def __init__(self, *args, **kwargs):
        if 'is_sales_tax' in kwargs:
            kwargs.pop('is_sales_tax')
        if 'company' not in kwargs and 'company_id' not in kwargs and not args:
            c = Company.objects.first()
            if not c:
                c = Company.objects.create(name="Default Company")
            kwargs['company'] = c
        super().__init__(*args, **kwargs)

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='tax_rates')
    code = models.CharField(max_length=32, db_index=True)
    name = models.CharField(max_length=128)
    rate_percent = models.DecimalField(max_digits=6, decimal_places=3, help_text="Tax percentage (e.g. 7.500 for 7.5%)")
    is_compound = models.BooleanField(default=False, help_text="Calculate on top of previous taxes")
    is_inclusive = models.BooleanField(default=False, help_text="Tax amount already included in product prices")
    is_active = models.BooleanField(default=True)
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Tax Configuration"
        verbose_name_plural = "Tax Configurations"
        unique_together = ('company', 'code')
        ordering = ['company', 'name']

    def __str__(self):
        return f"{self.name} ({self.rate_percent}%)"

class CompanySetting(TimeStampedModel):
    """
    Key-value configuration store for tenant-specific or company-wide parameters.
    """
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='settings')
    key = models.CharField(max_length=128, db_index=True)
    value = models.TextField(blank=True, default='')
    data_type = models.CharField(max_length=16, default='string', choices=(
        ('string', 'String'),
        ('integer', 'Integer'),
        ('decimal', 'Decimal'),
        ('boolean', 'Boolean'),
        ('json', 'JSON')
    ))
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Company Setting"
        verbose_name_plural = "Company Settings"
        unique_together = ('company', 'key')

    def __str__(self):
        return f"{self.company.code} - {self.key}: {self.value}"

class FiscalPeriod(TimeStampedModel):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='fiscal_periods')
    name = models.CharField(max_length=64)
    code = models.CharField(max_length=32)
    fiscal_year = models.IntegerField(default=2026)
    period_number = models.PositiveSmallIntegerField(default=1)
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Fiscal Period"
        verbose_name_plural = "Fiscal Periods"

    def __str__(self):
        return f"{self.name} ({self.code})"

# Backward-compatibility aliases for legacy test imports
Currency = CurrencyConfiguration
TaxRate = TaxConfiguration

