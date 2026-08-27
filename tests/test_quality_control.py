import pytest
from decimal import Decimal
from datetime import timedelta, date
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.organization.models import Company, Branch, CurrencyConfiguration
from apps.products.models import Product, ProductCategory
from apps.employees.models import Employee, EmploymentStatus
from apps.inventory.models import BatchNumber
from apps.quality_control.models import (
    InspectionPlan, InspectionType, InspectionMethod, InspectionStatus,
    QualityCheck, QualityCheckStatus, SeverityLevel, NonConformance,
    CAPA, CAPAStatus, DocumentControl, EquipmentCalibration, CustomerComplaint
)
from apps.quality_control.services import (
    InspectionPlanService, QualityCheckService, NonConformanceService,
    CAPAService, DocumentControlService, EquipmentCalibrationService,
    CustomerComplaintService, StatisticalProcessControlService
)

User = get_user_model()


@pytest.fixture
def company(db):
    currency = CurrencyConfiguration.objects.create(code='USD', name='US Dollar', symbol='$', is_base_currency=True)
    return Company.objects.create(name='Test Corp', code='TC', currency=currency)


@pytest.fixture
def branch(db, company):
    return Branch.objects.create(company=company, code='HQ', name='Headquarters', is_headquarters=True)


@pytest.fixture
def user(db):
    return User.objects.create_user(username='qamanager', email='qa@test.com', password='testpass123', is_staff=True)


@pytest.fixture
def employee(db, company, user):
    return Employee.objects.create(
        company=company,
        employee_id='EMP-001',
        first_name='Quality',
        last_name='Manager',
        work_email='qa@test.com',
        employment_type='full_time',
        status=EmploymentStatus.ACTIVE,
        user=user,
    )


@pytest.fixture
def product_category(db):
    return ProductCategory.objects.create(name='Electronics', code='ELEC')


@pytest.fixture
def product(db, company, product_category):
    return Product.objects.create(company=company, category=product_category, sku='ELEC-001', name='Widget', cost_price=Decimal('10.00'), selling_price=Decimal('20.00'))


@pytest.fixture
def batch(db, product):
    return BatchNumber.objects.create(product=product, batch_number='BATCH-2026-001', manufacturing_date=timezone.now().date(), expiry_date=timezone.now().date() + timedelta(days=365))


@pytest.fixture
def inspection_plan(db, company, branch, product):
    return InspectionPlan.objects.create(
        company=company,
        branch=branch,
        code='IP-001',
        name='Incoming Material Inspection',
        inspection_type=InspectionType.INCOMING,
        inspection_method=InspectionMethod.VISUAL,
        product=product,
        sample_size=5,
        acceptance_quality_level=Decimal('1.00'),
        rejection_quality_level=Decimal('4.00'),
        inspection_criteria='Check for visible defects',
        acceptance_limits='No visible cracks, correct dimensions',
        rejection_criteria='Any visible crack or dimension out of tolerance',
    )


class TestInspectionPlanService:
    def test_create_inspection_plan(self, company, branch, product):
        plan = InspectionPlanService.create_inspection_plan(
            company=company,
            branch=branch,
            code='IP-002',
            name='Final Inspection',
            inspection_type=InspectionType.FINAL,
            inspection_method=InspectionMethod.MEASUREMENT,
            product=product,
            sample_size=10,
            aql=Decimal('2.00'),
        )
        assert plan.id is not None
        assert plan.code == 'IP-002'

    def test_get_active_plans_for_product(self, company, product, inspection_plan):
        plans = InspectionPlanService.get_active_plans_for_product(company, product)
        assert len(plans) == 1
        assert plans[0].code == 'IP-001'

    def test_create_new_version(self, company, branch, product, inspection_plan):
        new_plan = InspectionPlanService.create_new_version(inspection_plan)
        assert new_plan.version == '1.1'
        assert new_plan.is_active
        inspection_plan.refresh_from_db()
        assert not inspection_plan.is_active

    def test_deactivate_plan(self, inspection_plan):
        InspectionPlanService.deactivate_plan(inspection_plan)
        inspection_plan.refresh_from_db()
        assert not inspection_plan.is_active
        assert inspection_plan.effective_until is not None


class TestQualityCheckService:
    def test_create_quality_check(self, company, branch, inspection_plan, product, employee):
        qc = QualityCheckService.create_quality_check(
            company=company,
            branch=branch,
            inspection_plan=inspection_plan,
            inspection_number='QC-TEST-001',
            product=product,
            quantity_submitted=10,
            inspector=employee,
        )
        assert qc.id is not None
        assert qc.inspection_number == 'QC-TEST-001'
        assert qc.status == InspectionStatus.DRAFT

    def test_calculate_score_pass(self, company, branch, inspection_plan, product, employee, user):
        qc = QualityCheckService.create_quality_check(
            company=company,
            branch=branch,
            inspection_plan=inspection_plan,
            inspection_number='QC-TEST-002',
            product=product,
            quantity_submitted=10,
            inspector=employee,
        )
        result = QualityCheckService.calculate_score(qc.id, defect_count=0, deviation_count=0, user=user)
        assert result['result'] == QualityCheckStatus.PASSED
        assert result['score'] == Decimal('100.00')
        qc.refresh_from_db()
        assert qc.status == InspectionStatus.COMPLETED

    def test_calculate_score_fail(self, company, branch, inspection_plan, product, employee, user):
        qc = QualityCheckService.create_quality_check(
            company=company,
            branch=branch,
            inspection_plan=inspection_plan,
            inspection_number='QC-TEST-003',
            product=product,
            quantity_submitted=10,
            inspector=employee,
        )
        result = QualityCheckService.calculate_score(qc.id, defect_count=5, deviation_count=0, user=user)
        assert result['result'] == QualityCheckStatus.FAILED
        assert result['defect_rate_percent'] == Decimal('50.00')

    def test_company_dashboard(self, company, inspection_plan, product, employee, user):
        qc = QualityCheckService.create_quality_check(
            company=company,
            branch=inspection_plan.branch,
            inspection_plan=inspection_plan,
            inspection_number='QC-DASH-001',
            product=product,
            quantity_submitted=10,
            inspector=employee,
        )
        QualityCheckService.calculate_score(qc.id, defect_count=1, deviation_count=0, user=user)
        dashboard = QualityCheckService.get_company_dashboard(company)
        assert dashboard['total_checks'] == 1
        assert dashboard['passed'] == 1


class TestNonConformanceService:
    def test_create_non_conformance(self, company, branch, product, employee):
        nc = NonConformanceService.create_non_conformance(
            company=company,
            branch=branch,
            source='inspection',
            product=product,
            severity=SeverityLevel.MAJOR,
            description='Defect found during inspection',
            reported_by=employee,
            estimated_cost_impact=Decimal('500.00'),
        )
        assert nc.id is not None
        assert nc.nc_number is not None

    def test_escalate_nc(self, company, branch, product, employee):
        nc = NonConformanceService.create_non_conformance(
            company=company,
            branch=branch,
            source='inspection',
            product=product,
            severity=SeverityLevel.CRITICAL,
            description='Critical defect',
            reported_by=employee,
        )
        NonConformanceService.escalate(nc.id, 'Urgent review required')
        nc.refresh_from_db()
        assert nc.is_escalated

    def test_close_nc(self, company, branch, product, employee):
        nc = NonConformanceService.create_non_conformance(
            company=company,
            branch=branch,
            source='inspection',
            product=product,
            severity=SeverityLevel.MINOR,
            description='Minor defect',
            reported_by=employee,
        )
        NonConformanceService.close(nc.id, resolution_notes='Fixed', closed_by=employee.user)
        nc.refresh_from_db()
        assert nc.status == CAPAStatus.CLOSED


class TestCAPAService:
    def test_create_capa(self, company, branch, employee):
        capa = CAPAService.create_capa(
            company=company,
            branch=branch,
            title='Replace faulty component',
            description='Replace and test',
            target_completion_date=date.today() + timedelta(days=7),
            owner=employee,
            capa_type='Corrective',
        )
        assert capa.id is not None
        assert capa.capa_number is not None

    def test_update_status(self, company, branch, employee):
        capa = CAPAService.create_capa(
            company=company,
            branch=branch,
            title='Update process',
            description='Review and update SOP',
            owner=employee,
        )
        CAPAService.update_status(capa.id, CAPAStatus.ACTION_PLANNED, notes='Plan defined')
        capa.refresh_from_db()
        assert capa.status == CAPAStatus.ACTION_PLANNED

    def test_verify_effectiveness(self, company, branch, employee, user):
        capa = CAPAService.create_capa(
            company=company,
            branch=branch,
            title='Verify fix',
            description='Test effectiveness',
            owner=employee,
        )
        CAPAService.verify_effectiveness(capa.id, verification_method='Test run', verification_result='Passed', is_effective=True, reviewer=user)
        capa.refresh_from_db()
        assert capa.is_effective
        assert capa.status == CAPAStatus.CLOSED


class TestDocumentControlService:
    def test_create_document(self, company, branch, employee):
        doc = DocumentControlService.create_document(
            company=company,
            branch=branch,
            document_number='QD-001',
            document_type='sop',
            title='Incoming Inspection SOP',
            content='Step 1: Receive\nStep 2: Inspect\nStep 3: Record',
            authored_by=employee,
        )
        assert doc.id is not None
        assert doc.document_number == 'QD-001'

    def test_approve_document(self, company, branch, employee, user):
        doc = DocumentControlService.create_document(
            company=company,
            branch=branch,
            document_number='QD-002',
            document_type='work_instruction',
            title='Calibration WI',
            content='Steps here',
            authored_by=employee,
        )
        DocumentControlService.approve(doc.id, approved_by=user)
        doc.refresh_from_db()
        assert doc.approved_by == user
        assert doc.approved_at is not None


class TestEquipmentCalibrationService:
    def test_register_equipment(self, company, branch):
        eq = EquipmentCalibrationService.register_equipment(
            company=company,
            branch=branch,
            equipment_code='EQ-001',
            equipment_name='Digital Scale',
            equipment_type='Scale',
            calibration_frequency_days=180,
            range_min=Decimal('0.00'),
            range_max=Decimal('1000.00'),
            units='g',
        )
        assert eq.id is not None
        assert eq.next_calibration_date is not None

    def test_record_calibration(self, company, branch):
        eq = EquipmentCalibrationService.register_equipment(
            company=company,
            branch=branch,
            equipment_code='EQ-002',
            equipment_name='Pressure Gauge',
            equipment_type='Gauge',
            calibration_frequency_days=365,
        )
        cal_date = date.today()
        next_cal = cal_date + timedelta(days=365)
        eq = EquipmentCalibrationService.record_calibration(
            equipment_id=eq.id,
            calibration_date=cal_date,
            certificate_number='CERT-2026-001',
            agency='Internal Lab',
            next_calibration_date=next_cal,
        )
        eq.refresh_from_db()
        assert eq.last_calibration_date == cal_date
        assert eq.next_calibration_date == next_cal
        assert eq.calibration_status == 'current'


class TestCustomerComplaintService:
    def test_create_complaint(self, company, product, employee):
        from apps.crm.models import Customer
        customer = Customer.objects.create(company=company, name='Acme Corp', email='acme@test.com')
        complaint = CustomerComplaintService.create_complaint(
            company=company,
            customer=customer,
            product=product,
            complaint_category='Defect',
            severity=SeverityLevel.MAJOR,
            description='Product arrived damaged',
            received_by=employee,
        )
        assert complaint.id is not None
        assert complaint.complaint_number is not None

    def test_assign_complaint(self, company, product, employee):
        from apps.crm.models import Customer
        customer = Customer.objects.create(company=company, name='Beta Ltd', email='beta@test.com')
        complaint = CustomerComplaintService.create_complaint(
            company=company,
            customer=customer,
            product=product,
            complaint_category='Performance',
            severity=SeverityLevel.MINOR,
            description='Performance issue',
            received_by=employee,
        )
        CustomerComplaintService.assign(complaint.id, assigned_to=employee)
        complaint.refresh_from_db()
        assert complaint.assigned_to == employee
        assert complaint.status == 'investigation'


class TestStatisticalProcessControlService:
    def test_calculate_control_limits(self):
        measurements = [10.0, 10.2, 9.8, 10.1, 9.9, 10.3, 9.7, 10.0, 10.1, 9.9]
        result = StatisticalProcessControlService.calculate_control_limits(measurements, usl=12.0, lsl=8.0)
        assert 'mean' in result
        assert 'std_dev' in result
        assert 'cp' in result
        assert 'cpk' in result
        assert result['cp'] > 0

    def test_calculate_without_limits(self):
        measurements = [5.0, 5.1, 4.9, 5.2, 4.8]
        result = StatisticalProcessControlService.calculate_control_limits(measurements)
        assert 'mean' in result
        assert 'ucl' in result
        assert 'lcl' in result
        assert 'cp' not in result

    def test_detect_special_causes(self):
        measurements = [10.0] * 8 + [15.0]
        mean = 10.0
        std_dev = 0.0
        with pytest.raises(ValidationError):
            StatisticalProcessControlService.detect_special_causes(measurements, mean, std_dev)

    def test_detect_trend(self):
        measurements = [10.0, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 11.0]
        mean = sum(measurements) / len(measurements)
        import statistics
        std_dev = statistics.stdev(measurements)
        alerts = StatisticalProcessControlService.detect_special_causes(measurements, mean, std_dev)
        assert len(alerts) > 0
