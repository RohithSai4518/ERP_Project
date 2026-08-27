from django import forms
from .models import (
    InspectionPlan, QualityCheck, NonConformance, CAPA,
    DocumentControl, EquipmentCalibration, CustomerComplaint
)


class InspectionPlanForm(forms.ModelForm):
    class Meta:
        model = InspectionPlan
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'inspection_type': forms.Select(attrs={'class': 'form-select'}),
            'inspection_method': forms.Select(attrs={'class': 'form-select'}),
            'product': forms.Select(attrs={'class': 'form-select'}),
            'process_step': forms.TextInput(attrs={'class': 'form-control'}),
            'sample_size': forms.NumberInput(attrs={'class': 'form-control'}),
            'acceptance_quality_level': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'rejection_quality_level': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'inspection_criteria': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'acceptance_limits': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'rejection_criteria': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'frequency': forms.TextInput(attrs={'class': 'form-control'}),
            'is_mandatory': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'requires_lab': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'estimated_duration_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'required_certifications': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'equipment_needed': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'effective_from': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'effective_until': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'version': forms.TextInput(attrs={'class': 'form-control'}),
        }


class QualityCheckForm(forms.ModelForm):
    class Meta:
        model = QualityCheck
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'inspection_plan': forms.Select(attrs={'class': 'form-select'}),
            'product': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.Select(attrs={'class': 'form-select'}),
            'lot_identifier': forms.TextInput(attrs={'class': 'form-control'}),
            'quantity_submitted': forms.NumberInput(attrs={'class': 'form-control'}),
            'quantity_inspected': forms.NumberInput(attrs={'class': 'form-control'}),
            'inspector': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'result': forms.Select(attrs={'class': 'form-select'}),
            'findings_summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'measured_values': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': '{"criteria_name": value, ...}'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'corrective_action_required': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'scheduled_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'inspection_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class NonConformanceForm(forms.ModelForm):
    class Meta:
        model = NonConformance
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'source': forms.TextInput(attrs={'class': 'form-control'}),
            'product': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.Select(attrs={'class': 'form-select'}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'root_cause': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'quantity_affected': forms.NumberInput(attrs={'class': 'form-control'}),
            'estimated_cost_impact': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'reported_by': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'containment_action': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'containment_completed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'resolution_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'escalation_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class CAPAForm(forms.ModelForm):
    class Meta:
        model = CAPA
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'non_conformance': forms.Select(attrs={'class': 'form-select'}),
            'capa_type': forms.TextInput(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'target_completion_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'owner': forms.Select(attrs={'class': 'form-select'}),
            'reviewer': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'progress_percent': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '100'}),
            'planned_actions': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'actual_actions': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'verification_method': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'verification_result': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_effective': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class DocumentControlForm(forms.ModelForm):
    class Meta:
        model = DocumentControl
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'document_number': forms.TextInput(attrs={'class': 'form-control'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'revision': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
            'applicable_processes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'applicable_departments': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'effective_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'review_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'authored_by': forms.Select(attrs={'class': 'form-select'}),
            'approved_by': forms.Select(attrs={'class': 'form-select'}),
            'is_confidential': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class EquipmentCalibrationForm(forms.ModelForm):
    class Meta:
        model = EquipmentCalibration
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'branch': forms.Select(attrs={'class': 'form-select'}),
            'equipment_code': forms.TextInput(attrs={'class': 'form-control'}),
            'equipment_name': forms.TextInput(attrs={'class': 'form-control'}),
            'equipment_type': forms.TextInput(attrs={'class': 'form-control'}),
            'manufacturer': forms.TextInput(attrs={'class': 'form-control'}),
            'model_number': forms.TextInput(attrs={'class': 'form-control'}),
            'serial_number': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'assigned_department': forms.TextInput(attrs={'class': 'form-control'}),
            'purchase_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'purchase_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'calibration_frequency_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'last_calibration_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'next_calibration_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'calibration_certificate_number': forms.TextInput(attrs={'class': 'form-control'}),
            'calibration_agency': forms.TextInput(attrs={'class': 'form-control'}),
            'measurement_uncertainty': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'range_min': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'range_max': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'units': forms.TextInput(attrs={'class': 'form-control'}),
            'condition_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CustomerComplaintForm(forms.ModelForm):
    class Meta:
        model = CustomerComplaint
        fields = '__all__'
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'product': forms.Select(attrs={'class': 'form-select'}),
            'batch_number': forms.Select(attrs={'class': 'form-select'}),
            'invoice_reference': forms.TextInput(attrs={'class': 'form-control'}),
            'complaint_category': forms.TextInput(attrs={'class': 'form-control'}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'reported_by_customer': forms.TextInput(attrs={'class': 'form-control'}),
            'received_by': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'resolution': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'escalation_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_escalated': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class QualityCheckScoreForm(forms.Form):
    defect_count = forms.IntegerField(min_value=0, initial=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    deviation_count = forms.IntegerField(min_value=0, initial=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    findings_summary = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}), required=False)
    remarks = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}), required=False)
