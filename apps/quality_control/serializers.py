from rest_framework import serializers
from .models import (
    InspectionPlan, QualityCheck, NonConformance, CAPA,
    DocumentControl, EquipmentCalibration, CustomerComplaint
)


class InspectionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionPlan
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class QualityCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = QualityCheck
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'inspection_number', 'defect_rate_percent', 'overall_score')


class NonConformanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NonConformance
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'nc_number')


class CAPASerializer(serializers.ModelSerializer):
    class Meta:
        model = CAPA
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'capa_number')


class DocumentControlSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentControl
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'document_number')


class EquipmentCalibrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentCalibration
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'equipment_code')


class CustomerComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerComplaint
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'complaint_number')


class QualityDashboardSerializer(serializers.Serializer):
    total_checks = serializers.IntegerField()
    passed = serializers.IntegerField()
    failed = serializers.IntegerField()
    conditional = serializers.IntegerField()
    pass_rate_percent = serializers.DecimalField(max_digits=5, decimal_places=2)
    fail_rate_percent = serializers.DecimalField(max_digits=5, decimal_places=2)
    average_score = serializers.DecimalField(max_digits=5, decimal_places=2)
    by_type = serializers.DictField()
