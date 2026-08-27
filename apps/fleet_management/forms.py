from django import forms
from .models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory
)


class VehicleTypeModelForm(forms.ModelForm):
    class Meta:
        model = VehicleTypeModel
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'vehicle_category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'typical_fuel_type': forms.Select(attrs={'class': 'form-select'}),
            'fuel_economy_kmpl': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'load_capacity_kg': forms.NumberInput(attrs={'class': 'form-control'}),
            'passenger_capacity': forms.NumberInput(attrs={'class': 'form-control'}),
            'recommended_service_interval_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'recommended_service_interval_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'estimated_annual_maintenance_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'estimated_annual_fuel_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'estimated_depreciation_rate_percent': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'vehicle_id': forms.TextInput(attrs={'class': 'form-control'}),
            'registration_number': forms.TextInput(attrs={'class': 'form-control'}),
            'vin': forms.TextInput(attrs={'class': 'form-control'}),
            'engine_number': forms.TextInput(attrs={'class': 'form-control'}),
            'make': forms.TextInput(attrs={'class': 'form-control'}),
            'model': forms.TextInput(attrs={'class': 'form-control'}),
            'model_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'color': forms.TextInput(attrs={'class': 'form-control'}),
            'fuel_type': forms.Select(attrs={'class': 'form-select'}),
            'fuel_tank_capacity_liters': forms.NumberInput(attrs={'class': 'form-control'}),
            'odometer_reading_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'current_market_value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'residual_value': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'assigned_driver': forms.Select(attrs={'class': 'form-select'}),
            'assigned_department': forms.TextInput(attrs={'class': 'form-control'}),
            'current_location': forms.TextInput(attrs={'class': 'form-control'}),
            'last_service_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'last_service_odometer': forms.NumberInput(attrs={'class': 'form-control'}),
            'next_service_due_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'next_service_due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'registration_expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fitness_certificate_expiry': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'pollution_certificate_expiry': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gps_tracker_id': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_policy_number': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_provider': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'features': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class VehicleAssignmentForm(forms.ModelForm):
    class Meta:
        model = VehicleAssignment
        fields = '__all__'
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'assignment_type': forms.Select(attrs={'class': 'form-select'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control'}),
            'route': forms.TextInput(attrs={'class': 'form-control'}),
            'start_odometer': forms.NumberInput(attrs={'class': 'form-control'}),
            'authorized_by': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class MaintenanceScheduleForm(forms.ModelForm):
    class Meta:
        model = MaintenanceSchedule
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'schedule_name': forms.TextInput(attrs={'class': 'form-control'}),
            'maintenance_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'frequency': forms.Select(attrs={'class': 'form-select'}),
            'frequency_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'frequency_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'frequency_runtime_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'estimated_duration_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'estimated_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'required_skills': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'parts_checklist': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'vendor': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'grace_period_days': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class MaintenanceRecordForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRecord
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'schedule': forms.Select(attrs={'class': 'form-select'}),
            'maintenance_type': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'scheduled_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'odometer_at_service': forms.NumberInput(attrs={'class': 'form-control'}),
            'work_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'parts_replaced': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'labor_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'vendor_name': forms.TextInput(attrs={'class': 'form-control'}),
            'vendor_invoice_number': forms.TextInput(attrs={'class': 'form-control'}),
            'parts_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'labor_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'other_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'technician': forms.Select(attrs={'class': 'form-select'}),
            'approved_by': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class FuelLogForm(forms.ModelForm):
    class Meta:
        model = FuelLog
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'log_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'odometer_reading_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'fuel_type': forms.Select(attrs={'class': 'form-select'}),
            'quantity_liters': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'is_full_tank': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'fuel_station_name': forms.TextInput(attrs={'class': 'form-control'}),
            'fuel_station_location': forms.TextInput(attrs={'class': 'form-control'}),
            'receipt_number': forms.TextInput(attrs={'class': 'form-control'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'purpose': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class InsurancePolicyForm(forms.ModelForm):
    class Meta:
        model = InsurancePolicy
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'policy_number': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_type': forms.Select(attrs={'class': 'form-select'}),
            'provider': forms.TextInput(attrs={'class': 'form-control'}),
            'agent_name': forms.TextInput(attrs={'class': 'form-control'}),
            'agent_contact': forms.TextInput(attrs={'class': 'form-control'}),
            'coverage_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'premium_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'premium_payment_frequency': forms.TextInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'deductible_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'coverage_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'renewal_reminder_days': forms.NumberInput(attrs={'class': 'form-control'}),
        }


class VehicleInspectionForm(forms.ModelForm):
    class Meta:
        model = VehicleInspection
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'inspection_type': forms.Select(attrs={'class': 'form-select'}),
            'inspection_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'odometer_reading_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'result': forms.Select(attrs={'class': 'form-select'}),
            'checklist': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
            'defects_found': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'corrective_actions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'inspector': forms.Select(attrs={'class': 'form-select'}),
            'reviewed_by': forms.Select(attrs={'class': 'form-select'}),
            'is_completed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class IncidentReportForm(forms.ModelForm):
    class Meta:
        model = IncidentReport
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'incident_type': forms.Select(attrs={'class': 'form-select'}),
            'incident_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'incident_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'gps_coordinates': forms.TextInput(attrs={'class': 'form-control'}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'weather_conditions': forms.TextInput(attrs={'class': 'form-control'}),
            'road_conditions': forms.TextInput(attrs={'class': 'form-control'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'other_drivers_involved': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'witnesses': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'police_report_number': forms.TextInput(attrs={'class': 'form-control'}),
            'police_station': forms.TextInput(attrs={'class': 'form-control'}),
            'vehicle_damage_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'estimated_repair_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'actual_repair_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'insurance_claim_filed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'insurance_claim_number': forms.TextInput(attrs={'class': 'form-control'}),
            'insurance_settlement_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'injuries_reported': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'injury_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_vehicle_operational': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'downtime_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class TireInventoryForm(forms.ModelForm):
    class Meta:
        model = TireInventory
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'serial_number': forms.TextInput(attrs={'class': 'form-control'}),
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
            'model': forms.TextInput(attrs={'class': 'form-control'}),
            'size': forms.TextInput(attrs={'class': 'form-control'}),
            'position': forms.Select(attrs={'class': 'form-select'}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'supplier': forms.TextInput(attrs={'class': 'form-control'}),
            'current_tread_depth_mm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'new_tread_depth_mm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'minimum_tread_depth_mm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'mileage_on_tire_km': forms.NumberInput(attrs={'class': 'form-control'}),
            'last_rotation_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'last_rotation_odometer': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_retreaded': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'retread_count': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_spare': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_retired': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
