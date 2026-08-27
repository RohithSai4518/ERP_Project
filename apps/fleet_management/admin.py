from django.contrib import admin
from .models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory
)


@admin.register(VehicleTypeModel)
class VehicleTypeModelAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'vehicle_category', 'typical_fuel_type', 'passenger_capacity', 'is_active')
    list_filter = ('company', 'vehicle_category', 'typical_fuel_type', 'is_active')
    search_fields = ('code', 'name', 'description')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('vehicle_id', 'registration_number', 'company', 'branch', 'vehicle_type', 'status', 'assigned_driver', 'odometer_reading_km', 'is_service_due')
    list_filter = ('company', 'branch', 'vehicle_type__vehicle_category', 'status', 'fuel_type')
    search_fields = ('vehicle_id', 'registration_number', 'vin', 'make', 'model', 'engine_number')
    readonly_fields = ('created_at', 'updated_at', 'vehicle_id', 'is_service_due', 'days_until_service_due')


@admin.register(VehicleAssignment)
class VehicleAssignmentAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'driver', 'assignment_type', 'is_current', 'assigned_at', 'distance_covered_km')
    list_filter = ('assignment_type', 'is_current')
    search_fields = ('vehicle__vehicle_id', 'vehicle__registration_number', 'driver__employee_id', 'driver__first_name', 'driver__last_name', 'purpose', 'route')
    readonly_fields = ('created_at', 'updated_at', 'assigned_at')


@admin.register(MaintenanceSchedule)
class MaintenanceScheduleAdmin(admin.ModelAdmin):
    list_display = ('schedule_name', 'company', 'vehicle', 'vehicle_type', 'maintenance_type', 'frequency', 'next_due_date', 'is_active')
    list_filter = ('company', 'branch', 'maintenance_type', 'frequency', 'is_active')
    search_fields = ('schedule_name', 'description', 'vendor')
    readonly_fields = ('created_at', 'updated_at', 'next_due_date')


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ('record_number', 'company', 'vehicle', 'maintenance_type', 'status', 'scheduled_date', 'total_cost', 'technician')
    list_filter = ('company', 'branch', 'maintenance_type', 'status')
    search_fields = ('record_number', 'vehicle__registration_number', 'work_description', 'vendor_name', 'vendor_invoice_number')
    readonly_fields = ('created_at', 'updated_at', 'record_number', 'total_cost')
    date_hierarchy = 'scheduled_date'


@admin.register(FuelLog)
class FuelLogAdmin(admin.ModelAdmin):
    list_display = ('log_number', 'company', 'vehicle', 'log_date', 'quantity_liters', 'unit_price', 'total_cost', 'fuel_economy', 'driver')
    list_filter = ('company', 'branch', 'fuel_type', 'log_date')
    search_fields = ('log_number', 'vehicle__registration_number', 'fuel_station_name', 'receipt_number', 'purpose')
    readonly_fields = ('created_at', 'updated_at', 'log_number', 'total_cost', 'fuel_economy')
    date_hierarchy = 'log_date'


@admin.register(InsurancePolicy)
class InsurancePolicyAdmin(admin.ModelAdmin):
    list_display = ('policy_number', 'company', 'vehicle', 'insurance_type', 'provider', 'status', 'expiry_date', 'premium_amount')
    list_filter = ('company', 'insurance_type', 'status')
    search_fields = ('policy_number', 'vehicle__registration_number', 'provider', 'agent_name', 'coverage_details')
    readonly_fields = ('created_at', 'updated_at', 'policy_number')
    date_hierarchy = 'expiry_date'


@admin.register(VehicleInspection)
class VehicleInspectionAdmin(admin.ModelAdmin):
    list_display = ('inspection_number', 'company', 'vehicle', 'inspection_type', 'inspection_date', 'result', 'is_completed', 'inspector')
    list_filter = ('company', 'branch', 'inspection_type', 'result', 'is_completed')
    search_fields = ('inspection_number', 'vehicle__registration_number', 'defects_found', 'corrective_actions')
    readonly_fields = ('created_at', 'updated_at', 'inspection_number')


@admin.register(IncidentReport)
class IncidentReportAdmin(admin.ModelAdmin):
    list_display = ('incident_number', 'company', 'vehicle', 'incident_type', 'severity', 'status', 'incident_date', 'estimated_repair_cost')
    list_filter = ('company', 'branch', 'incident_type', 'severity', 'status', 'insurance_claim_filed')
    search_fields = ('incident_number', 'vehicle__registration_number', 'description', 'police_report_number', 'insurance_claim_number')
    readonly_fields = ('created_at', 'updated_at', 'incident_number')
    date_hierarchy = 'incident_date'


@admin.register(TireInventory)
class TireInventoryAdmin(admin.ModelAdmin):
    list_display = ('vehicle', 'brand', 'model', 'size', 'position', 'current_tread_depth_mm', 'tread_wear_percent', 'is_retired', 'last_rotation_date')
    list_filter = ('company', 'branch', 'is_retired', 'is_spare', 'is_retreaded')
    search_fields = ('serial_number', 'brand', 'model', 'size', 'vehicle__registration_number')
    readonly_fields = ('created_at', 'updated_at', 'serial_number', 'tread_wear_percent', 'is_worn_out')
