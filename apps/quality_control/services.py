from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q, F, Case, When, Value, IntegerField, FloatField
from django.core.exceptions import ValidationError
from datetime import timedelta, date
from apps.organization.models import Company
from apps.inventory.models import Product, BatchNumber
from apps.employees.models import Employee
from .models import (
    InspectionPlan, InspectionType, InspectionMethod, InspectionStatus,
    QualityCheck, QualityCheckStatus, SeverityLevel, NonConformance, CAPA,
    CAPAStatus, DocumentControl, EquipmentCalibration, CustomerComplaint
)


class InspectionPlanService:
    """
    Service for managing inspection plan lifecycle, versioning, and applicability.
    """

    @classmethod
    def create_inspection_plan(cls, company, branch, code, name, inspection_type, inspection_method,
                                product=None, process_step='', sample_size=1, aql=Decimal('1.00'),
                                inspection_criteria='', acceptance_limits='', rejection_criteria='',
                                frequency='per_lot', is_mandatory=True, **kwargs) -> InspectionPlan:
        with transaction.atomic():
            plan = InspectionPlan.objects.create(
                company=company,
                branch=branch,
                code=code,
                name=name,
                inspection_type=inspection_type,
                inspection_method=inspection_method,
                product=product,
                process_step=process_step,
                sample_size=sample_size,
                acceptance_quality_level=aql,
                inspection_criteria=inspection_criteria,
                acceptance_limits=acceptance_limits,
                rejection_criteria=rejection_criteria,
                frequency=frequency,
                is_mandatory=is_mandatory,
                **kwargs
            )
            return plan

    @classmethod
    def get_active_plans_for_product(cls, company, product) -> list:
        today = timezone.now().date()
        return list(
            InspectionPlan.objects.filter(company=company, product=product, is_active=True)
            .filter(Q(effective_until__isnull=True) | Q(effective_until__gte=today))
            .filter(effective_from__lte=today)
            .order_by('-version', 'inspection_type')
        )

    @classmethod
    def create_new_version(cls, existing_plan, effective_from=None) -> InspectionPlan:
        with transaction.atomic():
            if existing_plan.is_active:
                existing_plan.is_active = False
                existing_plan.save(update_fields=['is_active', 'updated_at'])
            
            version_parts = existing_plan.version.split('.')
            new_version = f"{version_parts[0]}.{int(version_parts[1]) + 1}" if len(version_parts) == 2 else f"{existing_plan.version}.1"
            
            effective = effective_from or timezone.now().date()
            new_plan = InspectionPlan.objects.create(
                company=existing_plan.company,
                branch=existing_plan.branch,
                code=existing_plan.code,
                name=existing_plan.name,
                inspection_type=existing_plan.inspection_type,
                inspection_method=existing_plan.inspection_method,
                product=existing_plan.product,
                process_step=existing_plan.process_step,
                sample_size=existing_plan.sample_size,
                acceptance_quality_level=existing_plan.acceptance_quality_level,
                rejection_quality_level=existing_plan.rejection_quality_level,
                inspection_criteria=existing_plan.inspection_criteria,
                acceptance_limits=existing_plan.acceptance_limits,
                rejection_criteria=existing_plan.rejection_criteria,
                frequency=existing_plan.frequency,
                is_mandatory=existing_plan.is_mandatory,
                requires_lab=existing_plan.requires_lab,
                estimated_duration_minutes=existing_plan.estimated_duration_minutes,
                required_certifications=existing_plan.required_certifications,
                equipment_needed=existing_plan.equipment_needed,
                is_active=True,
                effective_from=effective,
                version=new_version,
            )
            return new_plan

    @classmethod
    def deactivate_plan(cls, plan, superseded_date=None) -> None:
        with transaction.atomic():
            plan.is_active = False
            plan.effective_until = superseded_date or timezone.now().date()
            plan.save(update_fields=['is_active', 'effective_until', 'updated_at'])


class QualityCheckService:
    """
    Service for executing quality checks, calculating scores, and determining pass/fail outcomes.
    """

    @classmethod
    def create_quality_check(cls, company, branch, inspection_plan, inspection_number, product,
                              quantity_submitted, batch_number=None, lot_identifier='',
                              inspector=None, measured_values=None, **kwargs) -> QualityCheck:
        with transaction.atomic():
            qc = QualityCheck.objects.create(
                company=company,
                branch=branch,
                inspection_plan=inspection_plan,
                inspection_number=inspection_number,
                product=product,
                batch_number=batch_number,
                lot_identifier=lot_identifier,
                quantity_submitted=quantity_submitted,
                quantity_inspected=min(quantity_submitted, inspection_plan.sample_size),
                inspector=inspector,
                measured_values=measured_values or {},
                **kwargs
            )
            return qc

    @classmethod
    def start_inspection(cls, quality_check_id, user=None) -> QualityCheck:
        qc = QualityCheck.objects.get(id=quality_check_id)
        if qc.status == InspectionStatus.DRAFT:
            qc.status = InspectionStatus.IN_PROGRESS
            qc.save(update_fields=['status', 'updated_at'])
        return qc

    @classmethod
    def calculate_score(cls, quality_check_id, defect_count, deviation_count,
                        measured_values=None) -> dict:
        qc = QualityCheck.objects.select_related('inspection_plan').get(id=quality_check_id)
        plan = qc.inspection_plan
        
        qc.defect_count = defect_count
        qc.deviation_count = deviation_count
        qc.measured_values = measured_values or qc.measured_values
        
        inspected = max(qc.quantity_inspected, 1)
        defect_rate = (Decimal(defect_count) / Decimal(inspected)) * Decimal('100')
        qc.defect_rate_percent = defect_rate.quantize(Decimal('0.01'))
        
        if defect_rate <= plan.acceptance_quality_level:
            base_score = Decimal('100.00')
        elif defect_rate >= plan.rejection_quality_level:
            base_score = Decimal('0.00')
        else:
            aql = plan.acceptance_quality_level
            rql = plan.rejection_quality_level
            score_range = Decimal('100.00')
            if rql > aql:
                score_range = score_range * (Decimal('1.00') - (defect_rate - aql) / (rql - aql))
            base_score = score_range
        
        deviation_penalty = Decimal(deviation_count) * Decimal('0.5')
        final_score = max(Decimal('0.00'), min(Decimal('100.00'), base_score - deviation_penalty))
        qc.overall_score = final_score.quantize(Decimal('0.01'))
        
        if defect_rate > plan.rejection_quality_level:
            qc.result = QualityCheckStatus.FAILED
        elif deviation_count > 0 or defect_rate > plan.acceptance_quality_level:
            qc.result = QualityCheckStatus.CONDITIONAL
        else:
            qc.result = QualityCheckStatus.PASSED
        
        qc.status = InspectionStatus.COMPLETED
        qc.completed_date = timezone.now().date()
        if user:
            qc.reviewed_by = user
            qc.reviewed_at = timezone.now()
        qc.save(update_fields=['defect_count', 'deviation_count', 'measured_values',
                                'defect_rate_percent', 'overall_score', 'result', 'status',
                                'completed_date', 'reviewed_by', 'reviewed_at', 'updated_at'])
        
        return {
            'quality_check_id': qc.id,
            'result': qc.result,
            'score': qc.overall_score,
            'defect_rate_percent': qc.defect_rate_percent,
            'defect_count': defect_count,
            'deviation_count': deviation_count,
        }

    @classmethod
    def complete_check(cls, quality_check_id, findings_summary='', remarks='', user=None, **kwargs) -> QualityCheck:
        with transaction.atomic():
            qc = QualityCheck.objects.get(id=quality_check_id)
            if qc.status == InspectionStatus.IN_PROGRESS:
                qc.status = InspectionStatus.COMPLETED
                qc.findings_summary = findings_summary or qc.findings_summary
                qc.remarks = remarks or qc.remarks
                if user:
                    qc.reviewed_by = user
                    qc.reviewed_at = timezone.now()
                for k, v in kwargs.items():
                    if hasattr(qc, k):
                        setattr(qc, k, v)
                qc.save()
            return qc

    @classmethod
    def cancel_check(cls, quality_check_id, reason='') -> QualityCheck:
        with transaction.atomic():
            qc = QualityCheck.objects.get(id=quality_check_id)
            if qc.status in (InspectionStatus.DRAFT, InspectionStatus.SCHEDULED):
                qc.status = InspectionStatus.CANCELLED
                qc.remarks = (qc.remarks + f"\nCancelled: {reason}").strip()
                qc.save(update_fields=['status', 'remarks', 'updated_at'])
            return qc

    @classmethod
    def get_company_dashboard(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=30))
        end = end_date or today
        
        qs = QualityCheck.objects.filter(company=company, inspection_date__range=[start, end])
        total = qs.count()
        passed = qs.filter(result=QualityCheckStatus.PASSED).count()
        failed = qs.filter(result=QualityCheckStatus.FAILED).count()
        conditional = qs.filter(result=QualityCheckStatus.CONDITIONAL).count()
        
        pass_rate = (Decimal(passed) / Decimal(max(total, 1)) * Decimal('100')).quantize(Decimal('0.01'))
        fail_rate = (Decimal(failed) / Decimal(max(total, 1)) * Decimal('100')).quantize(Decimal('0.01'))
        
        avg_score = qs.aggregate(avg_score=Avg('overall_score'))['avg_score'] or Decimal('0.00')
        avg_score = avg_score.quantize(Decimal('0.01'))
        
        by_type = dict(
            qs.values('inspection_plan__inspection_type').annotate(
                count=Count('id'),
                passed=Count('id', filter=Q(result=QualityCheckStatus.PASSED)),
                failed=Count('id', filter=Q(result=QualityCheckStatus.FAILED)),
                avg_score=Avg('overall_score')
            ).values_list('inspection_plan__inspection_type', 'count', 'passed', 'failed', 'avg_score')
        )
        
        return {
            'period_start': start,
            'period_end': end,
            'total_checks': total,
            'passed': passed,
            'failed': failed,
            'conditional': conditional,
            'pass_rate_percent': pass_rate,
            'fail_rate_percent': fail_rate,
            'average_score': avg_score,
            'by_type': by_type,
        }


class NonConformanceService:
    """
    Service for non-conformance lifecycle, root cause analysis, and escalation.
    """

    @classmethod
    def create_non_conformance(cls, company, branch, source, product, severity, description,
                                batch_number=None, reported_by=None, assigned_to=None,
                                quantity_affected=0, estimated_cost_impact=Decimal('0.00'),
                                **kwargs) -> NonConformance:
        with transaction.atomic():
            nc = NonConformance.objects.create(
                company=company,
                branch=branch,
                source=source,
                product=product,
                severity=severity,
                description=description,
                batch_number=batch_number,
                reported_by=reported_by,
                assigned_to=assigned_to,
                quantity_affected=quantity_affected,
                estimated_cost_impact=estimated_cost_impact,
                **kwargs
            )
            if severity == SeverityLevel.CRITICAL:
                from apps.notifications.services import NotificationService
                from django.contrib.auth import get_user_model
                User = get_user_model()
                qm_users = User.objects.filter(groups__name='Quality Managers', is_active=True)
                for user in qm_users:
                    NotificationService.send_notification(
                        recipient=user,
                        title=f"Critical Non-Conformance: {nc.nc_number}",
                        message=f"A critical NC has been reported for {product.sku}. Immediate action required.",
                        category='error',
                        link_url=f"/quality-control/non-conformances/{nc.id}/"
                    )
            return nc

    @classmethod
    def escalate(cls, nc_id, escalation_notes='') -> NonConformance:
        with transaction.atomic():
            nc = NonConformance.objects.get(id=nc_id)
            nc.is_escalated = True
            nc.escalation_notes = escalation_notes
            nc.save(update_fields=['is_escalated', 'escalation_notes', 'updated_at'])
            
            from apps.notifications.services import NotificationService
            from django.contrib.auth import get_user_model
            User = get_user_model()
            qm_users = User.objects.filter(groups__name='Quality Managers', is_active=True)
            for user in qm_users:
                NotificationService.send_notification(
                    recipient=user,
                    title=f"Escalated NC: {nc.nc_number}",
                    message=f"Non-conformance {nc.nc_number} has been escalated for {nc.product.sku}.",
                    category='warning',
                    link_url=f"/quality-control/non-conformances/{nc.id}/"
                )
            return nc

    @classmethod
    def close(cls, nc_id, resolution_notes='', closed_by=None) -> NonConformance:
        with transaction.atomic():
            nc = NonConformance.objects.get(id=nc_id)
            nc.status = CAPAStatus.CLOSED
            nc.resolution_notes = resolution_notes
            nc.closed_at = timezone.now()
            nc.closed_by = closed_by
            nc.save(update_fields=['status', 'resolution_notes', 'closed_at', 'closed_by', 'updated_at'])
            return nc

    @classmethod
    def get_open_critical_ncs(cls, company) -> list:
        return list(
            NonConformance.objects.filter(company=company, severity=SeverityLevel.CRITICAL, is_deleted=False)
            .exclude(status__in=[CAPAStatus.CLOSED, CAPAStatus.CANCELLED])
            .select_related('product', 'reported_by', 'assigned_to')
            .order_by('-created_at')[:50]
        )

    @classmethod
    def get_nc_summary(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=30))
        end = end_date or today
        
        qs = NonConformance.objects.filter(company=company, created_at__range=[start, end], is_deleted=False)
        total = qs.count()
        by_severity = dict(
            qs.values('severity').annotate(count=Count('id')).values_list('severity', 'count')
        )
        by_source = dict(
            qs.values('source').annotate(count=Count('id')).values_list('source', 'count')
        )
        open_ncs = qs.exclude(status__in=[CAPAStatus.CLOSED, CAPAStatus.CANCELLED]).count()
        total_cost = qs.aggregate(total=Sum('estimated_cost_impact'))['total'] or Decimal('0.00')
        
        return {
            'period_start': start,
            'period_end': end,
            'total_ncs': total,
            'open_ncs': open_ncs,
            'by_severity': by_severity,
            'by_source': by_source,
            'total_cost_impact': total_cost.quantize(Decimal('0.01')),
        }


class CAPAService:
    """
    Service for CAPA lifecycle, action tracking, and effectiveness verification.
    """

    @classmethod
    def create_capa(cls, company, branch, title, description, target_completion_date=None,
                    owner=None, capa_type='Corrective', non_conformance=None, **kwargs) -> CAPA:
        with transaction.atomic():
            capa = CAPA.objects.create(
                company=company,
                branch=branch,
                title=title,
                description=description,
                target_completion_date=target_completion_date,
                owner=owner,
                capa_type=capa_type,
                non_conformance=non_conformance,
                **kwargs
            )
            return capa

    @classmethod
    def update_status(cls, capa_id, new_status, notes='') -> CAPA:
        with transaction.atomic():
            capa = CAPA.objects.get(id=capa_id)
            capa.status = new_status
            if notes:
                capa.notes = (capa.notes + f"\n[{timezone.now().strftime('%Y-%m-%d')}] {notes}").strip()
            if new_status == CAPAStatus.IMPLEMENTED:
                capa.actual_completion_date = timezone.now().date()
            elif new_status == CAPAStatus.CLOSED:
                capa.progress_percent = 100
            capa.save(update_fields=['status', 'notes', 'actual_completion_date', 'progress_percent', 'updated_at'])
            return capa

    @classmethod
    def set_progress(cls, capa_id, progress_percent, actual_actions='') -> CAPA:
        with transaction.atomic():
            capa = CAPA.objects.get(id=capa_id)
            capa.progress_percent = max(0, min(100, progress_percent))
            if actual_actions:
                capa.actual_actions = actual_actions
            capa.save(update_fields=['progress_percent', 'actual_actions', 'updated_at'])
            return capa

    @classmethod
    def verify_effectiveness(cls, capa_id, verification_method='', verification_result='', is_effective=False,
                              reviewer=None) -> CAPA:
        with transaction.atomic():
            capa = CAPA.objects.get(id=capa_id)
            capa.verification_method = verification_method
            capa.verification_result = verification_result
            capa.is_effective = is_effective
            capa.reviewer = reviewer
            if is_effective:
                capa.status = CAPAStatus.CLOSED
                capa.progress_percent = 100
                capa.actual_completion_date = timezone.now().date()
            capa.save()
            return capa

    @classmethod
    def get_open_capas(cls, company, owner=None) -> list:
        qs = CAPA.objects.filter(company=company).exclude(status__in=[CAPAStatus.CLOSED, CAPAStatus.CANCELLED])
        if owner:
            qs = qs.filter(owner=owner)
        return list(qs.select_related('owner', 'non_conformance', 'branch').order_by('target_completion_date', 'capa_number'))


class DocumentControlService:
    """
    Service for quality document versioning, approval workflows, and distribution.
    """

    @classmethod
    def create_document(cls, company, branch, document_number, document_type, title, content,
                        authored_by, **kwargs) -> DocumentControl:
        with transaction.atomic():
            doc = DocumentControl.objects.create(
                company=company,
                branch=branch,
                document_number=document_number,
                document_type=document_type,
                title=title,
                content=content,
                authored_by=authored_by,
                **kwargs
            )
            return doc

    @classmethod
    def supersede(cls, document_id, superseded_by_doc=None, reason='', user=None) -> DocumentControl:
        with transaction.atomic():
            old_doc = DocumentControl.objects.get(id=document_id)
            old_doc.is_superseded = True
            old_doc.superseded_date = timezone.now().date()
            old_doc.is_active = False
            old_doc.save(update_fields=['is_superseded', 'superseded_date', 'is_active', 'updated_at'])
            
            if superseded_by_doc:
                old_doc.notes = (old_doc.notes + f"\nSuperseded by {superseded_by_doc.document_number} Rev.{superseded_by_doc.revision}: {reason}").strip()
                old_doc.save(update_fields=['notes', 'updated_at'])
            return old_doc

    @classmethod
    def approve(cls, document_id, approved_by) -> DocumentControl:
        with transaction.atomic():
            doc = DocumentControl.objects.get(id=document_id)
            doc.approved_by = approved_by
            doc.approved_at = timezone.now()
            doc.is_active = True
            doc.save(update_fields=['approved_by', 'approved_at', 'is_active', 'updated_at'])
            return doc

    @classmethod
    def get_documents_for_review(cls, company, days_ahead=30) -> list:
        review_deadline = timezone.now().date() + timedelta(days=days_ahead)
        return list(
            DocumentControl.objects.filter(company=company, is_active=True, is_superseded=False)
            .filter(review_date__lte=review_deadline)
            .order_by('review_date')
        )


class EquipmentCalibrationService:
    """
    Service for tracking calibration schedules, generating alerts, and maintenance history.
    """

    @classmethod
    def register_equipment(cls, company, branch, equipment_code, equipment_name, equipment_type,
                            calibration_frequency_days=365, range_min=None, range_max=None,
                            units='', **kwargs) -> EquipmentCalibration:
        with transaction.atomic():
            next_cal = timezone.now().date() + timedelta(days=calibration_frequency_days)
            eq = EquipmentCalibration.objects.create(
                company=company,
                branch=branch,
                equipment_code=equipment_code,
                equipment_name=equipment_name,
                equipment_type=equipment_type,
                calibration_frequency_days=calibration_frequency_days,
                next_calibration_date=next_cal,
                range_min=range_min,
                range_max=range_max,
                units=units,
                **kwargs
            )
            return eq

    @classmethod
    def record_calibration(cls, equipment_id, calibration_date, certificate_number='',
                            agency='', uncertainty=None, next_calibration_date=None, condition_notes='') -> EquipmentCalibration:
        with transaction.atomic():
            eq = EquipmentCalibration.objects.get(id=equipment_id)
            eq.last_calibration_date = calibration_date
            eq.next_calibration_date = next_calibration_date or (calibration_date + timedelta(days=eq.calibration_frequency_days))
            eq.calibration_certificate_number = certificate_number
            eq.calibration_agency = agency
            if uncertainty is not None:
                eq.measurement_uncertainty = uncertainty
            if condition_notes:
                eq.condition_notes = (eq.condition_notes + f"\n[{calibration_date}] {condition_notes}").strip()
            
            today = timezone.now().date()
            if eq.next_calibration_date < today:
                eq.calibration_status = 'overdue'
            elif eq.next_calibration_date <= today + timedelta(days=30):
                eq.calibration_status = 'due_soon'
            else:
                eq.calibration_status = 'current'
            
            eq.save()
            return eq

    @classmethod
    def get_overdue_calibrations(cls, company) -> list:
        today = timezone.now().date()
        return list(
            EquipmentCalibration.objects.filter(company=company, is_active=True)
            .filter(next_calibration_date__lt=today)
            .exclude(calibration_status='retired')
            .select_related('branch')
            .order_by('next_calibration_date')
        )

    @classmethod
    def retire_equipment(cls, equipment_id, reason='') -> EquipmentCalibration:
        with transaction.atomic():
            eq = EquipmentCalibration.objects.get(id=equipment_id)
            eq.is_active = False
            eq.calibration_status = 'retired'
            eq.retired_date = timezone.now().date()
            eq.retired_reason = reason
            eq.save(update_fields=['is_active', 'calibration_status', 'retired_date', 'retired_reason', 'updated_at'])
            return eq

    @classmethod
    def get_calibration_heatmap(cls, company, months_ahead=12) -> dict:
        today = timezone.now().date()
        end = today + timedelta(days=30 * months_ahead)
        qs = EquipmentCalibration.objects.filter(company=company, is_active=True, calibration_status__in=['current', 'due_soon', 'overdue'])
        buckets = {}
        for eq in qs:
            key = eq.next_calibration_date.strftime('%Y-%m')
            buckets[key] = buckets.get(key, 0) + 1
        return {
            'period_start': today,
            'period_end': end,
            'calibrations_by_month': buckets,
        }


class StatisticalProcessControlService:
    """
    Service for SPC calculations: control charts, Cp/Cpk, process capability analysis.
    """

    @classmethod
    def calculate_control_limits(cls, measurements: list, usl: float = None, lsl: float = None) -> dict:
        import statistics
        n = len(measurements)
        if n < 2:
            raise ValidationError("At least 2 measurements are required for control limit calculation.")
        
        mean = statistics.mean(measurements)
        std_dev = statistics.stdev(measurements)
        
        ucl = mean + 3 * std_dev
        lcl = mean - 3 * std_dev
        
        result = {
            'sample_count': n,
            'mean': round(mean, 4),
            'std_dev': round(std_dev, 4),
            'ucl': round(ucl, 4),
            'lcl': round(lcl, 4),
            'center_line': round(mean, 4),
        }
        
        if usl is not None and lsl is not None and std_dev > 0:
            cp = round((usl - lsl) / (6 * std_dev), 4)
            cpu = round((usl - mean) / (3 * std_dev), 4)
            cpl = round((mean - lsl) / (3 * std_dev), 4)
            cpk = min(cpu, cpl)
            result.update({
                'usl': usl,
                'lsl': lsl,
                'cp': cp,
                'cpu': cpu,
                'cpl': cpl,
                'cpk': cpk,
                'process_capable': cpk >= 1.33,
            })
        return result

    @classmethod
    def detect_special_causes(cls, measurements: list, mean: float, std_dev: float) -> list:
        alerts = []
        n = len(measurements)
        ucl = mean + 3 * std_dev
        lcl = mean - 3 * std_dev
        
        for i, val in enumerate(measurements):
            if val > ucl or val < lcl:
                alerts.append({'index': i, 'value': val, 'type': 'out_of_control', 'rule': '3-sigma violation'})
            if i >= 7:
                last7 = measurements[i-6:i+1]
                last7_mean = sum(last7) / 7
                if all(v > mean for v in last7):
                    alerts.append({'index': i, 'value': val, 'type': 'trend', 'rule': '7 points above center line'})
                elif all(v < mean for v in last7):
                    alerts.append({'index': i, 'value': val, 'type': 'trend', 'rule': '7 points below center line'})
        
        return alerts


class CustomerComplaintService:
    """
    Service for customer complaint intake, investigation, and 8D resolution tracking.
    """

    @classmethod
    def create_complaint(cls, company, customer, product, complaint_category, severity, description,
                          batch_number=None, invoice_reference='', reported_by_customer='',
                          received_by=None, **kwargs) -> CustomerComplaint:
        with transaction.atomic():
            today = timezone.now().date()
            count_today = CustomerComplaint.objects.filter(
                company=company, complaint_date=today
            ).count() + 1
            complaint_number = f"CC-{today.strftime('%Y%m%d')}-{count_today:04d}"
            
            complaint = CustomerComplaint.objects.create(
                company=company,
                complaint_number=complaint_number,
                customer=customer,
                product=product,
                complaint_category=complaint_category,
                severity=severity,
                description=description,
                batch_number=batch_number,
                invoice_reference=invoice_reference,
                reported_by_customer=reported_by_customer,
                received_by=received_by,
                **kwargs
            )
            if severity == SeverityLevel.CRITICAL:
                from apps.notifications.services import NotificationService
                from django.contrib.auth import get_user_model
                User = get_user_model()
                qm_users = User.objects.filter(groups__name='Quality Managers', is_active=True)
                for user in qm_users:
                    NotificationService.send_notification(
                        recipient=user,
                        title=f"Critical Customer Complaint: {complaint.complaint_number}",
                        message=f"Customer {customer.name} has filed a critical quality complaint for {product.sku}.",
                        category='error',
                        link_url=f"/quality-control/complaints/{complaint.id}/"
                    )
            return complaint

    @classmethod
    def assign(cls, complaint_id, assigned_to) -> CustomerComplaint:
        with transaction.atomic():
            complaint = CustomerComplaint.objects.get(id=complaint_id)
            complaint.assigned_to = assigned_to
            complaint.status = 'investigation'
            complaint.save(update_fields=['assigned_to', 'status', 'updated_at'])
            return complaint

    @classmethod
    def resolve(cls, complaint_id, resolution='', resolved_by=None) -> CustomerComplaint:
        with transaction.atomic():
            complaint = CustomerComplaint.objects.get(id=complaint_id)
            complaint.status = 'resolved'
            complaint.resolution = resolution
            complaint.resolved_at = timezone.now()
            complaint.resolved_by = resolved_by
            complaint.save(update_fields=['status', 'resolution', 'resolved_at', 'resolved_by', 'updated_at'])
            return complaint

    @classmethod
    def get_complaint_trends(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=90))
        end = end_date or today
        
        qs = CustomerComplaint.objects.filter(company=company, complaint_date__range=[start, end])
        total = qs.count()
        by_category = dict(qs.values('complaint_category').annotate(count=Count('id')).values_list('complaint_category', 'count'))
        by_severity = dict(qs.values('severity').annotate(count=Count('id')).values_list('severity', 'count'))
        by_month = dict(
            qs.extra({'month': "strftime('%Y-%m', complaint_date)"})
            .values('month')
            .annotate(count=Count('id'))
            .values_list('month', 'count')
        )
        resolution_rate = (qs.filter(status='closed').count() / Decimal(max(total, 1)) * Decimal('100')).quantize(Decimal('0.01'))
        
        return {
            'period_start': start,
            'period_end': end,
            'total_complaints': total,
            'by_category': by_category,
            'by_severity': by_severity,
            'by_month': by_month,
            'resolution_rate_percent': resolution_rate,
        }
