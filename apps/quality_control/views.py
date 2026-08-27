from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Count, Avg, Sum
from apps.organization.models import Company, Branch
from apps.employees.models import Employee
from apps.inventory.models import Product
from .models import (
    InspectionPlan, InspectionType, InspectionMethod, InspectionStatus,
    QualityCheck, QualityCheckStatus, SeverityLevel, NonConformance, CAPA,
    CAPAStatus, DocumentControl, EquipmentCalibration, CustomerComplaint
)
from .services import (
    InspectionPlanService, QualityCheckService, NonConformanceService,
    CAPAService, DocumentControlService, EquipmentCalibrationService,
    CustomerComplaintService, StatisticalProcessControlService
)


class InspectionPlanListView(LoginRequiredMixin, ListView):
    model = InspectionPlan
    template_name = 'quality_control/inspection_plan_list.html'
    context_object_name = 'plans'
    paginate_by = 25

    def get_queryset(self):
        return InspectionPlan.objects.filter(is_deleted=False).select_related('company', 'branch', 'product').order_by('-created_at')


class InspectionPlanDetailView(LoginRequiredMixin, DetailView):
    model = InspectionPlan
    template_name = 'quality_control/inspection_plan_detail.html'
    context_object_name = 'plan'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['recent_checks'] = self.object.quality_checks.select_related('product', 'inspector').order_by('-inspection_date')[:20]
        return ctx


class InspectionPlanCreateView(LoginRequiredMixin, CreateView):
    model = InspectionPlan
    template_name = 'quality_control/inspection_plan_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:inspection_plan_list')

    def form_valid(self, form):
        plan = form.save()
        messages.success(self.request, f"Inspection plan '{plan.name}' created successfully.")
        return redirect('quality_control:inspection_plan_detail', pk=plan.pk)


class QualityCheckListView(LoginRequiredMixin, ListView):
    model = QualityCheck
    template_name = 'quality_control/quality_check_list.html'
    context_object_name = 'checks'
    paginate_by = 25

    def get_queryset(self):
        return QualityCheck.objects.filter(is_deleted=False).select_related(
            'company', 'branch', 'inspection_plan', 'product', 'inspector', 'reviewed_by'
        ).order_by('-inspection_date', '-inspection_number')


class QualityCheckDetailView(LoginRequiredMixin, DetailView):
    model = QualityCheck
    template_name = 'quality_control/quality_check_detail.html'
    context_object_name = 'check'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['related_ncs'] = self.object.non_conformances.select_related('product', 'assigned_to').all()
        return ctx


class QualityCheckCreateView(LoginRequiredMixin, CreateView):
    model = QualityCheck
    template_name = 'quality_control/quality_check_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:quality_check_list')

    def form_valid(self, form):
        qc = form.save(commit=False)
        today = timezone.now().date()
        count_today = QualityCheck.objects.filter(inspection_date=today).count() + 1
        qc.inspection_number = f"QC-{today.strftime('%Y%m%d')}-{count_today:04d}"
        qc.save()
        messages.success(self.request, f"Quality check '{qc.inspection_number}' created.")
        return redirect('quality_control:quality_check_detail', pk=qc.pk)


class StartInspectionView(LoginRequiredMixin, View):
    def post(self, request, pk):
        qc = QualityCheckService.start_inspection(pk, request.user)
        messages.success(request, f"Inspection {qc.inspection_number} started.")
        return redirect('quality_control:quality_check_detail', pk=pk)


class CompleteInspectionView(LoginRequiredMixin, View):
    def post(self, request, pk):
        defect_count = int(request.POST.get('defect_count', 0))
        deviation_count = int(request.POST.get('deviation_count', 0))
        findings = request.POST.get('findings_summary', '')
        remarks = request.POST.get('remarks', '')
        
        QualityCheckService.calculate_score(pk, defect_count, deviation_count, findings_summary=findings, remarks=remarks, user=request.user)
        messages.success(request, "Inspection completed and scored.")
        return redirect('quality_control:quality_check_detail', pk=pk)


class NonConformanceListView(LoginRequiredMixin, ListView):
    model = NonConformance
    template_name = 'quality_control/non_conformance_list.html'
    context_object_name = 'ncs'
    paginate_by = 25

    def get_queryset(self):
        return NonConformance.objects.filter(is_deleted=False).select_related(
            'company', 'branch', 'product', 'reported_by', 'assigned_to', 'closed_by'
        ).order_by('-created_at')


class NonConformanceDetailView(LoginRequiredMixin, DetailView):
    model = NonConformance
    template_name = 'quality_control/non_conformance_detail.html'
    context_object_name = 'nc'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['capas'] = self.object.capas.select_related('owner', 'reviewer').all()
        return ctx


class NonConformanceCreateView(LoginRequiredMixin, CreateView):
    model = NonConformance
    template_name = 'quality_control/non_conformance_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:non_conformance_list')

    def form_valid(self, form):
        nc = form.save(commit=False)
        today = timezone.now().date()
        count_today = NonConformance.objects.filter(created_at__date=today).count() + 1
        nc.nc_number = f"NC-{today.strftime('%Y%m%d')}-{count_today:04d}"
        nc.save()
        messages.success(self.request, f"Non-conformance '{nc.nc_number}' created.")
        return redirect('quality_control:non_conformance_detail', pk=nc.pk)


class EscalateNonConformanceView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notes = request.POST.get('escalation_notes', '')
        nc = NonConformanceService.escalate(pk, notes)
        messages.success(request, f"Non-conformance {nc.nc_number} escalated.")
        return redirect('quality_control:non_conformance_detail', pk=pk)


class CloseNonConformanceView(LoginRequiredMixin, View):
    def post(self, request, pk):
        resolution = request.POST.get('resolution_notes', '')
        nc = NonConformanceService.close(pk, resolution_notes=resolution, closed_by=request.user)
        messages.success(request, f"Non-conformance {nc.nc_number} closed.")
        return redirect('quality_control:non_conformance_detail', pk=pk)


class CAPAListView(LoginRequiredMixin, ListView):
    model = CAPA
    template_name = 'quality_control/capa_list.html'
    context_object_name = 'capas'
    paginate_by = 25

    def get_queryset(self):
        return CAPA.objects.filter(is_deleted=False).select_related('company', 'branch', 'owner', 'reviewer').order_by('target_completion_date', 'capa_number')


class CAPADetailView(LoginRequiredMixin, DetailView):
    model = CAPA
    template_name = 'quality_control/capa_detail.html'
    context_object_name = 'capa'


class CAPACreateView(LoginRequiredMixin, CreateView):
    model = CAPA
    template_name = 'quality_control/capa_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:capa_list')

    def form_valid(self, form):
        capa = form.save(commit=False)
        today = timezone.now().date()
        count_today = CAPA.objects.filter(created_at__date=today).count() + 1
        capa.capa_number = f"CAPA-{today.strftime('%Y%m%d')}-{count_today:04d}"
        capa.save()
        messages.success(self.request, f"CAPA '{capa.capa_number}' created.")
        return redirect('quality_control:capa_detail', pk=capa.pk)


class UpdateCAPAStatusView(LoginRequiredMixin, View):
    def post(self, request, pk):
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        capa = CAPAService.update_status(pk, new_status, notes)
        messages.success(request, f"CAPA {capa.capa_number} status updated to {capa.get_status_display()}.")
        return redirect('quality_control:capa_detail', pk=pk)


class DocumentControlListView(LoginRequiredMixin, ListView):
    model = DocumentControl
    template_name = 'quality_control/document_control_list.html'
    context_object_name = 'documents'
    paginate_by = 25

    def get_queryset(self):
        return DocumentControl.objects.filter(is_active=True).select_related('company', 'branch', 'authored_by').order_by('-effective_date')


class DocumentControlDetailView(LoginRequiredMixin, DetailView):
    model = DocumentControl
    template_name = 'quality_control/document_control_detail.html'
    context_object_name = 'document'


class DocumentControlCreateView(LoginRequiredMixin, CreateView):
    model = DocumentControl
    template_name = 'quality_control/document_control_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:document_control_list')

    def form_valid(self, form):
        doc = form.save(commit=False)
        today = timezone.now().date()
        count_today = DocumentControl.objects.filter(created_at__date=today).count() + 1
        doc.document_number = f"QD-{today.strftime('%Y%m%d')}-{count_today:04d}"
        doc.authored_by = self.request.user.employee_record if hasattr(self.request.user, 'employee_record') else None
        doc.save()
        messages.success(self.request, f"Document '{doc.document_number}' created.")
        return redirect('quality_control:document_control_detail', pk=doc.pk)


class ApproveDocumentView(LoginRequiredMixin, View):
    def post(self, request, pk):
        doc = DocumentControlService.approve(pk, request.user)
        messages.success(request, f"Document {doc.document_number} approved and published.")
        return redirect('quality_control:document_control_detail', pk=pk)


class EquipmentCalibrationListView(LoginRequiredMixin, ListView):
    model = EquipmentCalibration
    template_name = 'quality_control/equipment_calibration_list.html'
    context_object_name = 'equipment'
    paginate_by = 25

    def get_queryset(self):
        return EquipmentCalibration.objects.filter(is_active=True).select_related('company', 'branch').order_by('next_calibration_date')


class EquipmentCalibrationDetailView(LoginRequiredMixin, DetailView):
    model = EquipmentCalibration
    template_name = 'quality_control/equipment_calibration_detail.html'
    context_object_name = 'equipment'


class RecordCalibrationView(LoginRequiredMixin, View):
    def post(self, request, pk):
        calibration_date = request.POST.get('calibration_date') or timezone.now().date()
        certificate_number = request.POST.get('certificate_number', '')
        agency = request.POST.get('agency', '')
        uncertainty = request.POST.get('measurement_uncertainty')
        next_cal_date = request.POST.get('next_calibration_date')
        condition_notes = request.POST.get('condition_notes', '')
        
        eq = EquipmentCalibrationService.record_calibration(
            equipment_id=pk,
            calibration_date=calibration_date,
            certificate_number=certificate_number,
            agency=agency,
            uncertainty=float(uncertainty) if uncertainty else None,
            next_calibration_date=next_cal_date,
            condition_notes=condition_notes
        )
        messages.success(request, f"Calibration recorded for {eq.equipment_code}. Next due: {eq.next_calibration_date}.")
        return redirect('quality_control:equipment_calibration_detail', pk=pk)


class CustomerComplaintListView(LoginRequiredMixin, ListView):
    model = CustomerComplaint
    template_name = 'quality_control/customer_complaint_list.html'
    context_object_name = 'complaints'
    paginate_by = 25

    def get_queryset(self):
        return CustomerComplaint.objects.filter(is_deleted=False).select_related(
            'company', 'customer', 'product', 'received_by', 'assigned_to', 'resolved_by'
        ).order_by('-complaint_date', 'severity')


class CustomerComplaintDetailView(LoginRequiredMixin, DetailView):
    model = CustomerComplaint
    template_name = 'quality_control/customer_complaint_detail.html'
    context_object_name = 'complaint'


class CustomerComplaintCreateView(LoginRequiredMixin, CreateView):
    model = CustomerComplaint
    template_name = 'quality_control/customer_complaint_form.html'
    fields = '__all__'
    success_url = reverse_lazy('quality_control:customer_complaint_list')

    def form_valid(self, form):
        complaint = form.save(commit=False)
        complaint.received_by = self.request.user.employee_record if hasattr(self.request.user, 'employee_record') else None
        complaint.save()
        messages.success(self.request, f"Customer complaint '{complaint.complaint_number}' created.")
        return redirect('quality_control:customer_complaint_detail', pk=complaint.pk)


class QualityDashboardView(LoginRequiredMixin, View):
    template_name = 'quality_control/dashboard.html'

    def get(self, request):
        company = Company.objects.first()
        dashboard_data = {}
        
        if company:
            dashboard_data['checks_summary'] = QualityCheckService.get_company_dashboard(company)
            dashboard_data['nc_summary'] = NonConformanceService.get_nc_summary(company)
            dashboard_data['complaint_trends'] = CustomerComplaintService.get_complaint_trends(company)
            dashboard_data['open_critical_ncs'] = NonConformanceService.get_open_critical_ncs(company)
            dashboard_data['open_capas'] = CAPAService.get_open_capas(company)
            dashboard_data['overdue_calibrations'] = len(EquipmentCalibrationService.get_overdue_calibrations(company))
            dashboard_data['documents_for_review'] = len(DocumentControlService.get_documents_for_review(company))
        
        return render(request, self.template_name, {'dashboard': dashboard_data})


class SPCAnalysisView(LoginRequiredMixin, View):
    template_name = 'quality_control/spc_analysis.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        measurements_str = request.POST.get('measurements', '')
        usl = request.POST.get('usl')
        lsl = request.POST.get('lsl')
        
        try:
            measurements = [float(x.strip()) for x in measurements_str.split(',') if x.strip()]
            kwargs = {}
            if usl:
                kwargs['usl'] = float(usl)
            if lsl:
                kwargs['lsl'] = float(lsl)
            
            results = StatisticalProcessControlService.calculate_control_limits(measurements, **kwargs)
            special_causes = StatisticalProcessControlService.detect_special_causes(
                measurements, results['mean'], results['std_dev']
            )
            results['special_causes'] = special_causes
            return JsonResponse(results)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
