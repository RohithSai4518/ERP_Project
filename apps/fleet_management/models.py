from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, Branch
from apps.employees.models import Employee
from django.core.validators import MinValueValidator, MaxValueValidator


class VehicleStatus(models.TextChoices):
    ACTIVE = 'active', 'Active / In Service'
    INACTIVE = 'inactive', 'Inactive / Standby'
    UNDER_MAINTENANCE = 'under_maintenance', 'Under Maintenance'
    RETIRED = 'retired', 'Retired / Scrapped'
    SOLD = 'sold', 'Sold'


class VehicleType(models.TextChoices):
    SEDAN = 'sedan', 'Sedan / Car'
    SUV = 'suv', 'SUV'
    PICKUP = 'pickup', 'Pickup Truck'
    VAN = 'van', 'Van / Minivan'
    LIGHT_TRUCK = 'light_truck', 'Light Truck'
    MEDIUM_TRUCK = 'medium_truck', 'Medium Truck'
    HEAVY_TRUCK = 'heavy_truck', 'Heavy Truck'
    TRAILER = 'trailer', 'Trailer'
    BUS = 'bus', 'Bus / Shuttle'
    MOTORCYCLE = 'motorcycle', 'Motorcycle / Scooter'
    GENERATOR = 'generator', 'Generator / Power Unit'
    CRANE = 'crane', 'Crane / Lifting Equipment'
    OTHER = 'other', 'Other Equipment'


class FuelType(models.TextChoices):
    PETROL = 'petrol', 'Petrol / Gasoline'
    DIESEL = 'diesel', 'Diesel'
    ELECTRIC = 'electric', 'Electric'
    HYBRID = 'hybrid', 'Hybrid'
    LPG = 'lpg', 'LPG / Autogas'
    CNG = 'cng', 'CNG'
    OTHER = 'other', 'Other'


class MaintenanceType(models.TextChoices):
    PREVENTIVE = 'preventive', 'Preventive / Scheduled'
    CORRECTIVE = 'corrective', 'Corrective / Breakdown'
    EMERGENCY = 'emergency', 'Emergency Repair'
    INSPECTION = 'inspection', 'Routine Inspection'
    RECALL = 'recall', 'Manufacturer Recall'
    UPGRADE = 'upgrade', 'Upgrade / Modification'


class MaintenanceStatus(models.TextChoices):
    SCHEDULED = 'scheduled', 'Scheduled'
    IN_PROGRESS = 'in_progress', 'In Progress'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'
    OVERDUE = 'overdue', 'Overdue'


class InsuranceType(models.TextChoices):
    COMPREHENSIVE = 'comprehensive', 'Comprehensive'
    THIRD_PARTY = 'third_party', 'Third Party Only'
    THIRD_PARTY_FIRE_THEFT = 'third_party_ft', 'Third Party, Fire and Theft'
    LIABILITY = 'liability', 'Commercial Liability'
    CARGO = 'cargo', 'Cargo / Goods in Transit'
    PERSONAL_ACCIDENT = 'personal_accident', 'Personal Accident'


class IncidentType(models.TextChoices):
    ACCIDENT = 'accident', 'Accident / Collision'
    BREAKDOWN = 'breakdown', 'Mechanical Breakdown'
    THEFT = 'theft', 'Theft / Burglary'
    VANDALISM = 'vandalism', 'Vandalism'
    FIRE = 'fire', 'Fire / Explosion'
    FLOOD = 'flood', 'Flood / Water Damage'
    INJURY = 'injury', 'Personal Injury'
    PROPERTY_DAMAGE = 'property_damage', 'Property Damage'
    OTHER = 'other', 'Other'


class SeverityLevel(models.TextChoices):
    MINOR = 'minor', 'Minor'
    MODERATE = 'moderate', 'Moderate'
    MAJOR = 'major', 'Major'
    CRITICAL = 'critical', 'Critical'
    CATASTROPHIC = 'catastrophic', 'Catastrophic'


class VehicleTypeModel(TimeStampedModel):
    """
    Master data for vehicle types with typical specifications and cost estimates.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='vehicle_types')
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    vehicle_category = models.CharField(max_length=32, choices=VehicleType.choices, default=VehicleType.OTHER)
    description = models.TextField(blank=True, default='')
    
    typical_fuel_type = models.CharField(max_length=32, choices=FuelType.choices, default=FuelType.DIESEL)
    fuel_economy_kmpl = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True, help_text="Typical km per liter")
    load_capacity_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Payload capacity in kg")
    passenger_capacity = models.PositiveSmallIntegerField(default=1)
    
    recommended_service_interval_km = models.PositiveIntegerField(default=10000, help_text="Service interval in km")
    recommended_service_interval_days = models.PositiveIntegerField(default=180, help_text="Service interval in days")
    
    estimated_annual_maintenance_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    estimated_annual_fuel_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    estimated_depreciation_rate_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('15.00'), help_text="Annual depreciation %")
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Vehicle Type"
        verbose_name_plural = "Vehicle Types"
        ordering = ['name']

    def __str__(self):
        return f"{self.code} - {self.name} ({self.get_vehicle_category_display()})"


class Vehicle(TimeStampedModel, SoftDeleteModel):
    """
    Individual vehicle asset record with registration, specification, and operational tracking.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='vehicles')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='vehicles')
    vehicle_type = models.ForeignKey(VehicleTypeModel, on_delete=models.PROTECT, related_name='vehicles')
    
    vehicle_id = models.CharField(max_length=32, unique=True, db_index=True, help_text="Internal fleet ID (e.g. V-00042)")
    registration_number = models.CharField(max_length=32, unique=True, db_index=True, help_text="License plate / registration")
    vin = models.CharField(max_length=64, unique=True, db_index=True, help_text="Vehicle Identification Number")
    engine_number = models.CharField(max_length=64, blank=True, default='')
    
    make = models.CharField(max_length=64, help_text="Manufacturer (e.g. Toyota, Ford, Mercedes)")
    model = models.CharField(max_length=64, help_text="Model name/number")
    model_year = models.PositiveIntegerField(default=timezone.now().year)
    color = models.CharField(max_length=32, blank=True, default='')
    
    fuel_type = models.CharField(max_length=32, choices=FuelType.choices, default=FuelType.DIESEL)
    fuel_tank_capacity_liters = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    odometer_reading_km = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), help_text="Current odometer in km")
    
    purchase_date = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    current_market_value = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    residual_value = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    status = models.CharField(max_length=32, choices=VehicleStatus.choices, default=VehicleStatus.ACTIVE, db_index=True)
    
    assigned_driver = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_vehicles')
    assigned_department = models.CharField(max_length=64, blank=True, default='')
    current_location = models.CharField(max_length=128, blank=True, default='')
    
    last_service_date = models.DateField(null=True, blank=True)
    last_service_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    next_service_due_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    next_service_due_date = models.DateField(null=True, blank=True)
    
    registration_expiry_date = models.DateField(null=True, blank=True)
    fitness_certificate_expiry = models.DateField(null=True, blank=True)
    pollution_certificate_expiry = models.DateField(null=True, blank=True)
    
    gps_tracker_id = models.CharField(max_length=64, blank=True, default='', help_text="GPS/telematics device ID")
    
    insurance_policy_number = models.CharField(max_length=64, blank=True, default='')
    insurance_provider = models.CharField(max_length=128, blank=True, default='')
    insurance_expiry_date = models.DateField(null=True, blank=True)
    
    features = models.JSONField(default=dict, blank=True, help_text="Optional features: AC, GPS, camera, etc.")
    notes = models.TextField(blank=True, default='')
    image = models.ImageField(upload_to='vehicles/%Y/%m/', null=True, blank=True)
    
    class Meta:
        verbose_name = "Vehicle"
        verbose_name_plural = "Vehicles"
        ordering = ['vehicle_id']
        indexes = [
            models.Index(fields=['company', 'status']),
            models.Index(fields=['assigned_driver', 'status']),
            models.Index(fields=['next_service_due_date']),
        ]

    def __str__(self):
        return f"{self.vehicle_id} - {self.registration_number} [{self.get_status_display()}]"

    @property
    def is_service_due(self) -> bool:
        today = timezone.now().date()
        odometer_due = self.next_service_due_km and self.odometer_reading_km >= self.next_service_due_km
        date_due = self.next_service_due_date and today >= self.next_service_due_date
        return bool(odometer_due or date_due)

    @property
    def days_until_service_due(self) -> int:
        if not self.next_service_due_date:
            return -1
        delta = (self.next_service_due_date - timezone.now().date()).days
        return delta


class VehicleAssignment(TimeStampedModel):
    """
    Historical and current driver assignment records with route and purpose.
    """
    ASSIGNMENT_TYPE_CHOICES = (
        ('permanent', 'Permanent Assignment'),
        ('temporary', 'Temporary / Trip Assignment'),
        ('pool', 'Shared Pool'),
    )

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='assignments')
    driver = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='vehicle_assignments')
    assignment_type = models.CharField(max_length=32, choices=ASSIGNMENT_TYPE_CHOICES, default='temporary')
    
    assigned_at = models.DateTimeField(default=timezone.now)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    is_current = models.BooleanField(default=True, db_index=True)
    
    purpose = models.CharField(max_length=128, blank=True, default='', help_text="e.g. Delivery route, Sales visits")
    route = models.CharField(max_length=255, blank=True, default='', help_text="Assigned route / area")
    start_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    end_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    distance_covered_km = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    authorized_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='authorized_vehicle_assignments')
    notes = models.TextField(blank=True, default='')
    
    class Meta:
        verbose_name = "Vehicle Assignment"
        verbose_name_plural = "Vehicle Assignments"
        ordering = ['-assigned_at']

    def __str__(self):
        return f"{self.vehicle.vehicle_id} -> {self.driver.get_full_name()} ({self.assignment_type})"


class MaintenanceSchedule(TimeStampedModel):
    """
    Recurring preventive maintenance schedule linked to vehicle type or individual vehicle.
    """
    SCHEDULE_FREQUENCY_CHOICES = (
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('semi_annual', 'Semi-Annual'),
        ('annual', 'Annual'),
        ('by_odometer', 'By Odometer Reading'),
        ('by_runtime', 'By Engine Hours'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='maintenance_schedules')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='maintenance_schedules')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='maintenance_schedules', null=True, blank=True)
    vehicle_type = models.ForeignKey(VehicleTypeModel, on_delete=models.CASCADE, related_name='maintenance_schedules', null=True, blank=True)
    
    schedule_name = models.CharField(max_length=128)
    maintenance_type = models.CharField(max_length=32, choices=MaintenanceType.choices, default=MaintenanceType.PREVENTIVE)
    description = models.TextField(help_text="Detailed work scope and checklist")
    
    frequency = models.CharField(max_length=32, choices=SCHEDULE_FREQUENCY_CHOICES, default='monthly')
    frequency_days = models.PositiveIntegerField(null=True, blank=True, help_text="Days between services")
    frequency_km = models.PositiveIntegerField(null=True, blank=True, help_text="Km between services")
    frequency_runtime_hours = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="Engine hours between services")
    
    estimated_duration_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('2.00'))
    estimated_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    required_skills = models.TextField(blank=True, default='', help_text="Required technician certifications")
    parts_checklist = models.TextField(blank=True, default='', help_text="Parts / consumables to replace")
    vendor = models.CharField(max_length=128, blank=True, default='', help_text="Preferred service vendor")
    
    is_active = models.BooleanField(default=True)
    last_executed_date = models.DateField(null=True, blank=True)
    last_executed_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    next_due_date = models.DateField(null=True, blank=True)
    next_due_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    grace_period_days = models.PositiveIntegerField(default=7)
    
    class Meta:
        verbose_name = "Maintenance Schedule"
        verbose_name_plural = "Maintenance Schedules"
        ordering = ['next_due_date', 'schedule_name']

    def __str__(self):
        target = self.vehicle.vehicle_id if self.vehicle else self.vehicle_type.name
        return f"{target} - {self.schedule_name}"


class MaintenanceRecord(TimeStampedModel):
    """
    Actual execution record of a maintenance schedule item or ad-hoc repair.
    """
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('overdue', 'Overdue'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='maintenance_records')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='maintenance_records')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='maintenance_records')
    schedule = models.ForeignKey(MaintenanceSchedule, on_delete=models.SET_NULL, null=True, blank=True, related_name='records')
    
    record_number = models.CharField(max_length=32, unique=True, db_index=True)
    maintenance_type = models.CharField(max_length=32, choices=MaintenanceType.choices, default=MaintenanceType.PREVENTIVE)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='scheduled', db_index=True)
    
    scheduled_date = models.DateField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    odometer_at_service = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    work_description = models.TextField(help_text="Detailed description of work performed")
    parts_replaced = models.TextField(blank=True, default='', help_text="List of parts replaced")
    labor_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    
    vendor_name = models.CharField(max_length=128, blank=True, default='')
    vendor_invoice_number = models.CharField(max_length=64, blank=True, default='')
    
    parts_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    labor_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    other_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    technician = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='maintenance_performed')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_maintenance')
    approved_at = models.DateTimeField(null=True, blank=True)
    
    notes = models.TextField(blank=True, default='')
    attachments = models.JSONField(default=list, blank=True)
    next_service_due_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    next_service_due_date = models.DateField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Maintenance Record"
        verbose_name_plural = "Maintenance Records"
        ordering = ['-scheduled_date', '-record_number']
        indexes = [
            models.Index(fields=['company', 'status', 'scheduled_date']),
            models.Index(fields=['vehicle', 'completed_at']),
        ]

    def __str__(self):
        return f"MR-{self.record_number} - {self.vehicle.vehicle_id} [{self.get_status_display()}]"


class FuelLog(TimeStampedModel):
    """
    Fuel purchase and consumption log per vehicle.
    """
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='fuel_logs')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='fuel_logs')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='fuel_logs')
    
    log_number = models.CharField(max_length=32, unique=True, db_index=True)
    log_date = models.DateField(default=timezone.now)
    odometer_reading_km = models.DecimalField(max_digits=12, decimal_places=2, help_text="Odometer at time of refuel")
    
    fuel_type = models.CharField(max_length=32, choices=FuelType.choices, default=FuelType.DIESEL)
    quantity_liters = models.DecimalField(max_digits=10, decimal_places=2, help_text="Liters or kWh for electric")
    unit_price = models.DecimalField(max_digits=8, decimal_places=3, help_text="Price per liter/kWh")
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    is_full_tank = models.BooleanField(default=True, help_text="Was tank filled to full capacity")
    
    fuel_station_name = models.CharField(max_length=128, blank=True, default='')
    fuel_station_location = models.CharField(max_length=255, blank=True, default='')
    receipt_number = models.CharField(max_length=64, blank=True, default='')
    
    previous_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    distance_since_last = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fuel_economy = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="km per liter")
    
    driver = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='fuel_logs')
    purpose = models.CharField(max_length=128, blank=True, default='', help_text="e.g. Delivery route, Office commute")
    notes = models.TextField(blank=True, default='')
    receipt_image = models.ImageField(upload_to='fuel_receipts/%Y/%m/', null=True, blank=True)
    
    class Meta:
        verbose_name = "Fuel Log"
        verbose_name_plural = "Fuel Logs"
        ordering = ['-log_date', '-log_number']
        indexes = [
            models.Index(fields=['company', 'vehicle', 'log_date']),
        ]

    def __str__(self):
        return f"FL-{self.log_number} - {self.vehicle.vehicle_id} ({self.quantity_liters}L)"


class InsurancePolicy(TimeStampedModel):
    """
    Insurance policy records linked to vehicles.
    """
    POLICY_STATUS_CHOICES = (
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
        ('renewal_pending', 'Renewal Pending'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='insurance_policies')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='insurance_policies')
    
    policy_number = models.CharField(max_length=64, unique=True, db_index=True)
    insurance_type = models.CharField(max_length=32, choices=InsuranceType.choices, default=InsuranceType.COMPREHENSIVE)
    provider = models.CharField(max_length=128, help_text="Insurance company name")
    agent_name = models.CharField(max_length=128, blank=True, default='')
    agent_contact = models.CharField(max_length=64, blank=True, default='')
    
    coverage_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    premium_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    premium_payment_frequency = models.CharField(max_length=32, default='annual', help_text="monthly, quarterly, annual")
    
    start_date = models.DateField()
    expiry_date = models.DateField(db_index=True)
    
    deductible_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    coverage_details = models.TextField(blank=True, default='', help_text="Inclusions / exclusions summary")
    
    policy_document = models.FileField(upload_to='insurance_policies/%Y/%m/', null=True, blank=True)
    status = models.CharField(max_length=32, choices=POLICY_STATUS_CHOICES, default='active', db_index=True)
    
    renewal_reminder_days = models.PositiveIntegerField(default=30, help_text="Days before expiry to remind")
    is_renewed = models.BooleanField(default=False)
    renewal_policy_number = models.CharField(max_length=64, blank=True, default='')
    
    class Meta:
        verbose_name = "Insurance Policy"
        verbose_name_plural = "Insurance Policies"
        ordering = ['-expiry_date', 'vehicle__vehicle_id']
        indexes = [
            models.Index(fields=['company', 'status', 'expiry_date']),
            models.Index(fields=['vehicle', 'expiry_date']),
        ]

    def __str__(self):
        return f"INS-{self.policy_number} - {self.vehicle.registration_number} [{self.get_insurance_type_display()}]"


class VehicleInspection(TimeStampedModel):
    """
    Pre-trip, post-trip, and periodic vehicle condition inspection checklist.
    """
    INSPECTION_CHOICES = (
        ('pre_trip', 'Pre-Trip'),
        ('post_trip', 'Post-Trip'),
        ('mid_trip', 'Mid-Trip'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annual', 'Annual'),
    )

    RESULT_CHOICES = (
        ('pass', 'Pass'),
        ('conditional', 'Conditional Pass'),
        ('fail', 'Fail'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='vehicle_inspections')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='vehicle_inspections')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='inspections')
    driver = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicle_inspections')
    
    inspection_number = models.CharField(max_length=32, unique=True, db_index=True)
    inspection_type = models.CharField(max_length=32, choices=INSPECTION_CHOICES, default='pre_trip')
    inspection_date = models.DateField(default=timezone.now)
    odometer_reading_km = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    result = models.CharField(max_length=32, choices=RESULT_CHOICES, default='pass', db_index=True)
    
    checklist = models.JSONField(default=dict, help_text="JSON map of check items: {item_name: pass/fail/na, notes}")
    defects_found = models.TextField(blank=True, default='')
    corrective_actions = models.TextField(blank=True, default='')
    
    inspector = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicle_inspections_conducted')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicle_inspections_reviewed')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    is_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default='')
    attachments = models.JSONField(default=list, blank=True)
    
    class Meta:
        verbose_name = "Vehicle Inspection"
        verbose_name_plural = "Vehicle Inspections"
        ordering = ['-inspection_date', '-inspection_number']
        indexes = [
            models.Index(fields=['company', 'vehicle', 'inspection_type']),
            models.Index(fields=['result', 'inspection_date']),
        ]

    def __str__(self):
        return f"VI-{self.inspection_number} - {self.vehicle.vehicle_id} [{self.get_result_display()}]"


class IncidentReport(TimeStampedModel):
    """
    Accident, breakdown, theft, or other incident reporting with claims and repair tracking.
    """
    INCIDENT_STATUS_CHOICES = (
        ('reported', 'Reported'),
        ('investigating', 'Under Investigation'),
        ('repair_pending', 'Repair Pending'),
        ('repair_in_progress', 'Repair In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
        ('insurance_claim', 'Insurance Claim Filed'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='incident_reports')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='incident_reports')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='incident_reports')
    
    incident_number = models.CharField(max_length=32, unique=True, db_index=True)
    incident_type = models.CharField(max_length=32, choices=IncidentType.choices, default=IncidentType.OTHER)
    incident_date = models.DateField(default=timezone.now)
    incident_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True, default='', help_text="Incident location / address")
    gps_coordinates = models.CharField(max_length=64, blank=True, default='', help_text="Latitude, Longitude")
    
    severity = models.CharField(max_length=16, choices=SeverityLevel.choices, default=SeverityLevel.MINOR, db_index=True)
    description = models.TextField(help_text="Detailed description of the incident")
    weather_conditions = models.CharField(max_length=128, blank=True, default='')
    road_conditions = models.CharField(max_length=128, blank=True, default='')
    
    driver = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='incident_reports')
    other_drivers_involved = models.TextField(blank=True, default='', help_text="Other drivers / parties involved")
    witnesses = models.TextField(blank=True, default='', help_text="Witness names and contact info")
    
    police_report_number = models.CharField(max_length=64, blank=True, default='')
    police_station = models.CharField(max_length=128, blank=True, default='')
    
    vehicle_damage_description = models.TextField(blank=True, default='')
    estimated_repair_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    actual_repair_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    insurance_claim_filed = models.BooleanField(default=False)
    insurance_claim_number = models.CharField(max_length=64, blank=True, default='')
    insurance_settlement_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    
    injuries_reported = models.BooleanField(default=False)
    injury_description = models.TextField(blank=True, default='')
    
    status = models.CharField(max_length=32, choices=INCIDENT_STATUS_CHOICES, default='reported', db_index=True)
    root_cause = models.TextField(blank=True, default='')
    corrective_actions = models.TextField(blank=True, default='')
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='closed_incidents')
    
    is_vehicle_operational = models.BooleanField(default=True)
    downtime_days = models.PositiveIntegerField(default=0)
    
    photos = models.JSONField(default=list, blank=True, help_text="List of file paths for incident photos")
    documents = models.JSONField(default=list, blank=True, help_text="List of file paths for reports, claims, etc.")
    notes = models.TextField(blank=True, default='')
    
    class Meta:
        verbose_name = "Incident Report"
        verbose_name_plural = "Incident Reports"
        ordering = ['-incident_date', '-incident_number']
        indexes = [
            models.Index(fields=['company', 'incident_type', 'status']),
            models.Index(fields=['vehicle', 'incident_date']),
        ]

    def __str__(self):
        return f"INC-{self.incident_number} - {self.vehicle.vehicle_id} ({self.get_incident_type_display()})"


class TireInventory(TimeStampedModel):
    """
    Fleet tire inventory tracking per vehicle with tread depth and rotation history.
    """
    TIRE_POSITION_CHOICES = (
        ('front_left', 'Front Left'),
        ('front_right', 'Front Right'),
        ('rear_left_outer', 'Rear Left Outer'),
        ('rear_left_inner', 'Rear Left Inner'),
        ('rear_right_outer', 'Rear Right Outer'),
        ('rear_right_inner', 'Rear Right Inner'),
        ('spare', 'Spare'),
    )

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='tire_inventory')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='tire_inventory')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='tires')
    
    serial_number = models.CharField(max_length=64, unique=True, db_index=True, help_text="Tire serial / DOT code")
    brand = models.CharField(max_length=64)
    model = models.CharField(max_length=64)
    size = models.CharField(max_length=32, help_text="e.g. 205/55R16")
    position = models.CharField(max_length=32, choices=TIRE_POSITION_CHOICES)
    
    purchase_date = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    supplier = models.CharField(max_length=128, blank=True, default='')
    
    current_tread_depth_mm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Current tread depth in mm")
    new_tread_depth_mm = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('8.00'), help_text="New tread depth in mm")
    minimum_tread_depth_mm = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('1.60'), help_text="Legal minimum tread depth")
    
    mileage_on_tire_km = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_mileage_km = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    
    last_rotation_date = models.DateField(null=True, blank=True)
    last_rotation_odometer = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    
    is_retreaded = models.BooleanField(default=False)
    retread_count = models.PositiveSmallIntegerField(default=0)
    is_spare = models.BooleanField(default=False)
    is_retired = models.BooleanField(default=False)
    retired_date = models.DateField(null=True, blank=True)
    retired_reason = models.CharField(max_length=128, blank=True, default='')
    
    notes = models.TextField(blank=True, default='')
    
    class Meta:
        verbose_name = "Tire Inventory"
        verbose_name_plural = "Tire Inventories"
        ordering = ['vehicle', 'position']
        indexes = [
            models.Index(fields=['vehicle', 'is_retired']),
        ]

    def __str__(self):
        return f"{self.vehicle.vehicle_id} - {self.brand} {self.model} ({self.get_position_display()})"

    @property
    def tread_wear_percent(self) -> Decimal:
        if self.new_tread_depth_mm > 0:
            return ((self.new_tread_depth_mm - self.current_tread_depth_mm) / self.new_tread_depth_mm * Decimal('100')).quantize(Decimal('0.01'))
        return Decimal('0.00')

    @property
    def is_worn_out(self) -> bool:
        return self.current_tread_depth_mm is not None and self.current_tread_depth_mm <= self.minimum_tread_depth_mm
