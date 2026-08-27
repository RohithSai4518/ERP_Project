from rest_framework import serializers
from .models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory
)


class VehicleTypeModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleTypeModel
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'vehicle_id', 'is_service_due', 'days_until_service_due')


class VehicleAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleAssignment
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'assigned_at')


class MaintenanceScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceSchedule
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceRecord
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'record_number', 'total_cost')


class FuelLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = FuelLog
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'log_number', 'total_cost', 'fuel_economy')


class InsurancePolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = InsurancePolicy
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'policy_number')


class VehicleInspectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleInspection
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'inspection_number')


class IncidentReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentReport
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'incident_number')


class TireInventorySerializer(serializers.ModelSerializer):
    class Meta:
        model = TireInventory
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'serial_number', 'tread_wear_percent', 'is_worn_out')


class FleetDashboardSerializer(serializers.Serializer):
    total_vehicles = serializers.IntegerField()
    active = serializers.IntegerField()
    under_maintenance = serializers.IntegerField()
    inactive = serializers.IntegerField()
    retired = serializers.IntegerField()
    by_type = serializers.DictField()
    service_due = serializers.IntegerField()
    total_fleet_value = serializers.DecimalField(max_digits=16, decimal_places=2)
