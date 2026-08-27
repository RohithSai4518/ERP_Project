from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Branch, BusinessLocation
from apps.employees.models import Employee

class DepreciationMethod(models.TextChoices):
    STRAIGHT_LINE = 'straight_line', 'Straight-Line Depreciation'
    DECLINING_BALANCE = 'declining_balance', 'Double Declining Balance'

class AssetCategory(TimeStampedModel):
    """
    Asset classifications (e.g. IT Equipment, Vehicles, Office Furniture, Heavy Machinery).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    depreciation_method = models.CharField(max_length=32, choices=DepreciationMethod.choices, default=DepreciationMethod.STRAIGHT_LINE)
    useful_life_years = models.PositiveSmallIntegerField(default=5)
    salvage_value_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    description = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Asset Category"
        verbose_name_plural = "Asset Categories"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.useful_life_years} yrs)"

class AssetStatus(models.TextChoices):
    IN_STORAGE = 'in_storage', 'In Storage / Available'
    ASSIGNED = 'assigned', 'Assigned to Employee'
    IN_MAINTENANCE = 'in_maintenance', 'In Maintenance / Repair'
    DAMAGED = 'damaged', 'Damaged'
    DISPOSED = 'disposed', 'Disposed / Sold'
    WRITTEN_OFF = 'written_off', 'Written Off'

class Asset(TimeStampedModel, SoftDeleteModel):
    """
    Enterprise tangible capital asset master record.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'company' not in kwargs and 'company_id' not in kwargs:
                comp = Company.objects.first()
                if not comp:
                    comp = Company.objects.create(name="Default Corp", code="DEF")
                kwargs['company'] = comp
        super().__init__(*args, **kwargs)

    asset_code = models.CharField(max_length=32, unique=True, db_index=True, help_text="e.g. AST-00042")
    name = models.CharField(max_length=200, db_index=True)
    category = models.ForeignKey(AssetCategory, on_delete=models.PROTECT, related_name='assets')
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='assets')
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')
    location = models.ForeignKey(BusinessLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='assets')
    
    serial_number = models.CharField(max_length=128, blank=True, default='', db_index=True)
    model_number = models.CharField(max_length=128, blank=True, default='')
    manufacturer = models.CharField(max_length=128, blank=True, default='')
    
    # Acquisition & Valuation
    purchase_date = models.DateField(default=timezone.now)
    purchase_cost = models.DecimalField(max_digits=14, decimal_places=2)
    salvage_value = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    useful_life_years = models.PositiveSmallIntegerField(default=5)
    
    current_book_value = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    accumulated_depreciation = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    status = models.CharField(max_length=32, choices=AssetStatus.choices, default=AssetStatus.IN_STORAGE, db_index=True)
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_assets')
    assigned_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Company Asset"
        verbose_name_plural = "Company Assets"
        ordering = ['-purchase_date', 'name']

    def __str__(self):
        return f"{self.asset_code} - {self.name} (${self.current_book_value:,.2f})"

class AssetAssignmentHistory(TimeStampedModel):
    """
    Audit log of asset allocation and return from employees.
    """
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='assignment_history')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='asset_history')
    assigned_date = models.DateField(default=timezone.now)
    returned_date = models.DateField(null=True, blank=True)
    condition_on_assignment = models.CharField(max_length=128, default='Good / New')
    condition_on_return = models.CharField(max_length=128, blank=True, default='')
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Asset Assignment History"
        verbose_name_plural = "Asset Assignment Histories"
        ordering = ['-assigned_date']

    def __str__(self):
        return f"{self.asset.asset_code} -> {self.employee.get_full_name()}"

class AssetMaintenanceLog(TimeStampedModel):
    """
    Maintenance, repair, inspection, and service history.
    """
    MAINTENANCE_TYPES = (
        ('preventative', 'Scheduled Preventative Maintenance'),
        ('repair', 'Breakdown Repair'),
        ('upgrade', 'Hardware / Part Upgrade'),
        ('inspection', 'Safety / Quality Inspection'),
    )

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='maintenance_logs')
    service_date = models.DateField(default=timezone.now)
    maintenance_type = models.CharField(max_length=32, choices=MAINTENANCE_TYPES, default='preventative')
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    service_provider = models.CharField(max_length=128, blank=True, default='Internal Tech Support')
    next_service_due = models.DateField(null=True, blank=True)
    description = models.TextField()

    class Meta:
        verbose_name = "Asset Maintenance Log"
        verbose_name_plural = "Asset Maintenance Logs"
        ordering = ['-service_date']

    def __str__(self):
        return f"{self.asset.asset_code} - {self.get_maintenance_type_display()} (${self.cost:.2f})"

class DepreciationSchedule(TimeStampedModel):
    """
    Calculated annual depreciation schedule lines for financial reporting and GL posting.
    """
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='depreciation_schedules')
    year = models.PositiveSmallIntegerField()
    start_value = models.DecimalField(max_digits=14, decimal_places=2)
    depreciation_amount = models.DecimalField(max_digits=12, decimal_places=2)
    accumulated_depreciation = models.DecimalField(max_digits=14, decimal_places=2)
    end_value = models.DecimalField(max_digits=14, decimal_places=2)
    is_posted = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Depreciation Schedule Line"
        verbose_name_plural = "Depreciation Schedule Lines"
        unique_together = ('asset', 'year')
        ordering = ['year']

    def __str__(self):
        return f"{self.asset.asset_code} Year {self.year}: Depreciation ${self.depreciation_amount:,.2f} -> End Val ${self.end_value:,.2f}"

# Backward compatibility alias for tests
AssetMaintenance = AssetMaintenanceLog

