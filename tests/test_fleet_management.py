import pytest
from decimal import Decimal
from datetime import timedelta, date
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.organization.models import Company, Branch, CurrencyConfiguration
from apps.products.models import Product, ProductCategory
from apps.employees.models import Employee, EmploymentStatus
from apps.fleet_management.models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory, VehicleStatus, FuelType, MaintenanceType,
    IncidentType
)
from apps.fleet_management.services import (
    VehicleService, MaintenanceService, FuelLogService, InsuranceService,
    VehicleInspectionService, IncidentReportService, TireService
)

User = get_user_model()


@pytest.fixture
def company(db):
    currency = CurrencyConfiguration.objects.create(code='USD', name='US Dollar', symbol='$', is_base_currency=True)
    return Company.objects.create(name='Fleet Corp', code='FC', currency=currency)


@pytest.fixture
def branch(db, company):
    return Branch.objects.create(company=company, code='HQ', name='Headquarters', is_headquarters=True)


@pytest.fixture
def user(db):
    return User.objects.create_user(username='fleetmanager', email='fleet@test.com', password='testpass123', is_staff=True)


@pytest.fixture
def employee(db, company, user):
    return Employee.objects.create(
        company=company,
        employee_id='EMP-001',
        first_name='Fleet',
        last_name='Manager',
        work_email='fleet@test.com',
        employment_type='full_time',
        status=EmploymentStatus.ACTIVE,
        user=user,
    )


@pytest.fixture
def driver(db, company):
    return Employee.objects.create(
        company=company,
        employee_id='EMP-002',
        first_name='John',
        last_name='Driver',
        work_email='john@test.com',
        employment_type='full_time',
        status=EmploymentStatus.ACTIVE,
    )


@pytest.fixture
def vehicle_type(db, company):
    return VehicleTypeModel.objects.create(
        company=company,
        code='VT-SEDAN',
        name='Executive Sedan',
        vehicle_category='sedan',
        typical_fuel_type='petrol',
        fuel_economy_kmpl=Decimal('12.00'),
        passenger_capacity=4,
        recommended_service_interval_km=10000,
        recommended_service_interval_days=180,
    )


@pytest.fixture
def vehicle(db, company, branch, vehicle_type):
    return Vehicle.objects.create(
        company=company,
        branch=branch,
        vehicle_type=vehicle_type,
        vehicle_id='V-001',
        registration_number='ABC-123',
        vin='1HGCM82633A123456',
        make='Toyota',
        model='Camry',
        model_year=2022,
        fuel_type=FuelType.PETROL,
        odometer_reading_km=Decimal('50000.00'),
        purchase_price=Decimal('25000.00'),
        current_market_value=Decimal('22000.00'),
        status=VehicleStatus.ACTIVE,
    )


@pytest.fixture
def maintenance_schedule(db, company, branch, vehicle, vehicle_type):
    return MaintenanceSchedule.objects.create(
        company=company,
        branch=branch,
        vehicle=vehicle,
        schedule_name='Oil Change',
        maintenance_type=MaintenanceType.PREVENTIVE,
        description='Engine oil and filter change',
        frequency='monthly',
        frequency_days=30,
        estimated_duration_hours=Decimal('1.00'),
        estimated_cost=Decimal('100.00'),
        next_due_date=timezone.now().date() + timedelta(days=30),
    )


class TestVehicleService:
    def test_register_vehicle(self, company, branch, vehicle_type):
        vehicle = VehicleService.register_vehicle(
            company=company,
            branch=branch,
            vehicle_type=vehicle_type,
            vehicle_id='V-002',
            registration_number='XYZ-789',
            vin='2HGCM82633A654321',
            make='Ford',
            model='F-150',
            fuel_type=FuelType.DIESEL,
        )
        assert vehicle.id is not None
        assert vehicle.vehicle_id == 'V-002'

    def test_assign_driver(self, vehicle, driver, user):
        assignment = VehicleService.assign_driver(vehicle.id, driver, authorized_by=user)
        assert assignment.is_current
        vehicle.refresh_from_db()
        assert vehicle.assigned_driver == driver

    def test_unassign_driver(self, vehicle, driver, user):
        assignment = VehicleService.assign_driver(vehicle.id, driver, authorized_by=user)
        VehicleService.unassign_driver(assignment.id)
        assignment.refresh_from_db()
        assert not assignment.is_current
        vehicle.refresh_from_db()
        assert vehicle.assigned_driver is None

    def test_update_odometer(self, vehicle):
        VehicleService.update_odometer(vehicle.id, Decimal('60000.00'))
        vehicle.refresh_from_db()
        assert vehicle.odometer_reading_km == Decimal('60000.00')

    def test_retire_vehicle(self, vehicle):
        VehicleService.retire_vehicle(vehicle.id, reason='End of life')
        vehicle.refresh_from_db()
        assert vehicle.status == VehicleStatus.RETIRED

    def test_get_fleet_summary(self, company, vehicle):
        summary = VehicleService.get_fleet_summary(company)
        assert summary['total_vehicles'] == 1
        assert summary['active'] == 1
        assert 'by_type' in summary


class TestMaintenanceService:
    def test_create_schedule(self, company, branch, vehicle_type):
        schedule = MaintenanceService.create_schedule(
            company=company,
            branch=branch,
            schedule_name='Brake Inspection',
            maintenance_type=MaintenanceType.PREVENTIVE,
            description='Inspect brake pads and rotors',
            vehicle_type=vehicle_type,
            frequency='quarterly',
            frequency_days=90,
        )
        assert schedule.id is not None
        assert schedule.next_due_date is not None

    def test_create_maintenance_record(self, company, branch, vehicle):
        record = MaintenanceService.create_maintenance_record(
            company=company,
            branch=branch,
            vehicle=vehicle,
            record_number='MR-TEST-001',
            work_description='Oil change and filter replacement',
            parts_cost=Decimal('50.00'),
            labor_cost=Decimal('50.00'),
        )
        assert record.total_cost == Decimal('100.00')

    def test_complete_maintenance(self, company, branch, vehicle, maintenance_schedule):
        record = MaintenanceService.create_maintenance_record(
            company=company,
            branch=branch,
            vehicle=vehicle,
            record_number='MR-TEST-002',
            work_description='Brake pad replacement',
            schedule=maintenance_schedule,
        )
        next_due = timezone.now().date() + timedelta(days=30)
        MaintenanceService.complete_maintenance(record.id, next_due_km=Decimal('70000.00'), next_due_date=next_due)
        record.refresh_from_db()
        assert record.status == 'completed'
        vehicle.refresh_from_db()
        assert vehicle.last_service_date == timezone.now().date()

    def test_get_maintenance_cost_analysis(self, company, branch, vehicle):
        record = MaintenanceService.create_maintenance_record(
            company=company,
            branch=branch,
            vehicle=vehicle,
            record_number='MR-TEST-003',
            work_description='Tire rotation',
            parts_cost=Decimal('30.00'),
            labor_cost=Decimal('20.00'),
        )
        MaintenanceService.complete_maintenance(record.id)
        analysis = MaintenanceService.get_maintenance_cost_analysis(company)
        assert analysis['total_maintenance_cost'] == Decimal('50.00')
        assert analysis['total_services'] == 1


class TestFuelLogService:
    def test_create_fuel_log(self, company, branch, vehicle):
        log = FuelLogService.create_fuel_log(
            company=company,
            branch=branch,
            vehicle=vehicle,
            log_number='FL-TEST-001',
            log_date=timezone.now().date(),
            odometer_reading_km=Decimal('50500.00'),
            fuel_type=FuelType.DIESEL,
            quantity_liters=Decimal('50.00'),
            unit_price=Decimal('1.50'),
        )
        assert log.total_cost == Decimal('75.00')
        assert log.log_number == 'FL-TEST-001'

    def test_fuel_efficiency_report(self, company, branch, vehicle):
        log1 = FuelLogService.create_fuel_log(
            company=company,
            branch=branch,
            vehicle=vehicle,
            log_number='FL-TEST-002',
            log_date=timezone.now().date() - timedelta(days=30),
            odometer_reading_km=Decimal('50000.00'),
            quantity_liters=Decimal('50.00'),
            unit_price=Decimal('1.50'),
        )
        log2 = FuelLogService.create_fuel_log(
            company=company,
            branch=branch,
            vehicle=vehicle,
            log_number='FL-TEST-003',
            log_date=timezone.now().date(),
            odometer_reading_km=Decimal('50500.00'),
            quantity_liters=Decimal('50.00'),
            unit_price=Decimal('1.50'),
        )
        report = FuelLogService.get_fuel_efficiency_report(company)
        assert report['total_liters'] == Decimal('100.00')
        assert report['total_fuel_cost'] == Decimal('150.00')


class TestInsuranceService:
    def test_create_policy(self, company, vehicle):
        policy = InsuranceService.create_policy(
            company=company,
            vehicle=vehicle,
            policy_number='POL-001',
            provider='Test Insurance Co',
            insurance_type='comprehensive',
            coverage_amount=Decimal('50000.00'),
            premium_amount=Decimal('1200.00'),
            start_date=timezone.now().date(),
            expiry_date=timezone.now().date() + timedelta(days=365),
        )
        assert policy.id is not None
        assert policy.policy_number == 'POL-001'

    def test_check_expiring_policies(self, company, vehicle):
        policy = InsuranceService.create_policy(
            company=company,
            vehicle=vehicle,
            policy_number='POL-002',
            provider='Quick Insure',
            insurance_type='comprehensive',
            coverage_amount=Decimal('30000.00'),
            premium_amount=Decimal('800.00'),
            start_date=timezone.now().date() - timedelta(days=300),
            expiry_date=timezone.now().date() + timedelta(days=15),
        )
        expiring = InsuranceService.check_expiring_policies(company, days_ahead=30)
        assert len(expiring) == 1
        assert expiring[0].policy_number == 'POL-002'

    def test_renew_policy(self, company, vehicle):
        policy = InsuranceService.create_policy(
            company=company,
            vehicle=vehicle,
            policy_number='POL-003',
            provider='SafeGuard',
            insurance_type='third_party',
            coverage_amount=Decimal('20000.00'),
            premium_amount=Decimal('400.00'),
            start_date=timezone.now().date() - timedelta(days=300),
            expiry_date=timezone.now().date() + timedelta(days=15),
        )
        new_policy = InsuranceService.renew_policy(policy.id, new_policy_number='POL-003-R', new_expiry_date=timezone.now().date() + timedelta(days=365))
        assert new_policy.status == 'active'
        policy.refresh_from_db()
        assert policy.status == 'expired'


class TestVehicleInspectionService:
    def test_create_inspection(self, company, branch, vehicle, driver):
        inspection = VehicleInspectionService.create_inspection(
            company=company,
            branch=branch,
            vehicle=vehicle,
            inspection_type='pre_trip',
            driver=driver,
        )
        assert inspection.inspection_number is not None

    def test_complete_inspection(self, company, branch, vehicle, driver, user):
        inspection = VehicleInspectionService.create_inspection(
            company=company,
            branch=branch,
            vehicle=vehicle,
            inspection_type='post_trip',
            driver=driver,
        )
        VehicleInspectionService.complete_inspection(inspection.id, result='pass', checklist={'brakes': 'pass', 'tires': 'pass'}, inspector=user)
        inspection.refresh_from_db()
        assert inspection.result == 'pass'
        assert inspection.is_completed


class TestIncidentReportService:
    def test_create_incident_report(self, company, branch, vehicle, driver):
        incident = IncidentReportService.create_incident_report(
            company=company,
            branch=branch,
            vehicle=vehicle,
            incident_type=IncidentType.ACCIDENT,
            severity='major',
            description='Minor collision while parking',
            driver=driver,
        )
        assert incident.incident_number is not None

    def test_file_insurance_claim(self, company, branch, vehicle, driver):
        incident = IncidentReportService.create_incident_report(
            company=company,
            branch=branch,
            vehicle=vehicle,
            incident_type=IncidentType.BREAKDOWN,
            severity='minor',
            description='Engine overheating',
            driver=driver,
        )
        IncidentReportService.file_insurance_claim(incident.id, claim_number='CLM-001', insurance_settlement_amount=Decimal('5000.00'))
        incident.refresh_from_db()
        assert incident.insurance_claim_filed
        assert incident.insurance_claim_number == 'CLM-001'

    def test_close_incident(self, company, branch, vehicle, driver, user):
        incident = IncidentReportService.create_incident_report(
            company=company,
            branch=branch,
            vehicle=vehicle,
            incident_type=IncidentType.THEFT,
            severity='critical',
            description='Vehicle stolen from parking',
            driver=driver,
        )
        IncidentReportService.close_incident(incident.id, root_cause='Inadequate security', corrective_actions='Install GPS tracker', closed_by=user)
        incident.refresh_from_db()
        assert incident.status == 'closed'


class TestTireService:
    def test_install_tire(self, company, branch, vehicle):
        tire = TireService.install_tire(
            company=company,
            branch=branch,
            vehicle=vehicle,
            serial_number='TIRE-001',
            brand='Michelin',
            model='Pilot Sport',
            size='205/55R16',
            position='front_left',
            new_tread_depth_mm=Decimal('8.00'),
        )
        assert tire.id is not None
        assert tire.current_tread_depth_mm == Decimal('8.00')

    def test_record_rotation(self, company, branch, vehicle):
        tire = TireService.install_tire(
            company=company,
            branch=branch,
            vehicle=vehicle,
            serial_number='TIRE-002',
            brand='Bridgestone',
            model='Turanza',
            size='205/55R16',
            position='front_left',
        )
        TireService.record_rotation(tire.id, new_position='rear_left_outer')
        tire.refresh_from_db()
        assert tire.position == 'rear_left_outer'

    def test_update_tread_depth_worn_out(self, company, branch, vehicle):
        tire = TireService.install_tire(
            company=company,
            branch=branch,
            vehicle=vehicle,
            serial_number='TIRE-003',
            brand='Goodyear',
            model='Eagle',
            size='205/55R16',
            position='front_right',
            new_tread_depth_mm=Decimal('8.00'),
            minimum_tread_depth_mm=Decimal('1.60'),
        )
        TireService.update_tread_depth(tire.id, current_tread_depth_mm=Decimal('1.00'))
        tire.refresh_from_db()
        assert tire.is_retired
        assert tire.retired_reason == 'Tread depth below minimum'

    def test_get_worn_tires(self, company, branch, vehicle):
        tire1 = TireService.install_tire(
            company=company,
            branch=branch,
            vehicle=vehicle,
            serial_number='TIRE-004',
            brand='Continental',
            model='Conti',
            size='205/55R16',
            position='rear_left_inner',
            minimum_tread_depth_mm=Decimal('1.60'),
        )
        TireService.update_tread_depth(tire1.id, current_tread_depth_mm=Decimal('1.00'))
        worn = TireService.get_worn_tires(company)
        assert len(worn) >= 1
        assert worn[0].serial_number == 'TIRE-004'
