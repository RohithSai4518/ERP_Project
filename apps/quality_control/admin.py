from django.contrib import admin
from .models import (
    InspectionPlan, QualityCheck, NonConformance, CAPA,
    DocumentControl, EquipmentCalibration, CustomerComplaint
)


@admin.register(InspectionPlan)
class InspectionPlanAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'company', 'branch', 'inspection_type', 'inspection_method', 'sample_size', 'is_mandatory', 'is_active', 'version')
    list_filter = ('company', 'branch', 'inspection_type', 'inspection_method', 'is_mandatory', 'is_active')
    search_fields = ('code', 'name', 'process_step', 'inspection_criteria')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(QualityCheck)
class QualityCheckAdmin(admin.ModelAdmin):
    list_display = ('inspection_number', 'company', 'product', 'inspection_plan', 'inspection_date', 'status', 'result', 'defect_rate_percent', 'overall_score')
    list_filter = ('company', 'branch', 'inspection_plan__inspection_type', 'status', 'result', 'inspection_date')
    search_fields = ('inspection_number', 'product__sku', 'lot_identifier', 'findings_summary')
    readonly_fields = ('created_at', 'updated_at', 'inspection_number', 'defect_rate_percent', 'overall_score')
    date_hierarchy = 'inspection_date'


@admin.register(NonConformance)
class NonConformanceAdmin(admin.ModelAdmin):
    list_display = ('nc_number', 'company', 'product', 'severity', 'source', 'status', 'estimated_cost_impact', 'created_at')
    list_filter = ('company', 'branch', 'severity', 'status', 'source')
    search_fields = ('nc_number', 'product__sku', 'description', 'root_cause')
    readonly_fields = ('created_at', 'updated_at', 'nc_number')
    date_hierarchy = 'created_at'


@admin.register(CAPA)
class CAPAAdmin(admin.ModelAdmin):
    list_display = ('capa_number', 'company', 'title', 'capa_type', 'status', 'owner', 'progress_percent', 'is_effective', 'target_completion_date')
    list_filter = ('company', 'branch', 'capa_type', 'status', 'is_effective')
    search_fields = ('capa_number', 'title', 'description', 'actual_actions')
    readonly_fields = ('created_at', 'updated_at', 'capa_number')
    date_hierarchy = 'target_completion_date'


@admin.register(DocumentControl)
class DocumentControlAdmin(admin.ModelAdmin):
    list_display = ('document_number', 'company', 'document_type', 'title', 'revision', 'effective_date', 'is_superseded', 'approved_by', 'is_active')
    list_filter = ('company', 'branch', 'document_type', 'is_superseded', 'is_active')
    search_fields = ('document_number', 'title', 'content', 'applicable_processes')
    readonly_fields = ('created_at', 'updated_at', 'document_number')


@admin.register(EquipmentCalibration)
class EquipmentCalibrationAdmin(admin.ModelAdmin):
    list_display = ('equipment_code', 'equipment_name', 'company', 'branch', 'equipment_type', 'calibration_status', 'next_calibration_date', 'is_active')
    list_filter = ('company', 'branch', 'calibration_status', 'equipment_type', 'is_active')
    search_fields = ('equipment_code', 'equipment_name', 'serial_number', 'manufacturer', 'model_number')
    readonly_fields = ('created_at', 'updated_at', 'equipment_code')


@admin.register(CustomerComplaint)
class CustomerComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_number', 'company', 'customer', 'product', 'severity', 'status', 'is_escalated', 'complaint_date')
    list_filter = ('company', 'severity', 'status', 'is_escalated', 'complaint_category')
    search_fields = ('complaint_number', 'customer__name', 'product__sku', 'description', 'resolution')
    readonly_fields = ('created_at', 'updated_at', 'complaint_number')
    date_hierarchy = 'complaint_date'
