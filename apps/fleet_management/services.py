from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.db.models import Count, Sum, Avg, Q, F, Case, When, Value, IntegerField, FloatField
from django.core.exceptions import ValidationError
from datetime import timedelta, date
from apps.organization.models import Company, Branch
from apps.employees.models import Employee
from .models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory, VehicleStatus, MaintenanceType,
    FuelType, IncidentType
)


class VehicleService:
    """
    Service for vehicle lifecycle, assignment, and operational tracking.
    """

    @classmethod
    def register_vehicle(cls, company, branch, vehicle_type, vehicle_id, registration_number, vin,
                          make, model, model_year=None, fuel_type=FuelType.DIESEL, **kwargs) -> Vehicle:
        with transaction.atomic():
            if not model_year:
                model_year = timezone.now().year
            vehicle = Vehicle.objects.create(
                company=company,
                branch=branch,
                vehicle_type=vehicle_type,
                vehicle_id=vehicle_id,
                registration_number=registration_number,
                vin=vin,
                make=make,
                model=model,
                model_year=model_year,
                fuel_type=fuel_type,
                **kwargs
            )
            return vehicle

    @classmethod
    def assign_driver(cls, vehicle_id, driver, assignment_type='temporary', purpose='', route='',
                       authorized_by=None) -> VehicleAssignment:
        with transaction.atomic():
            vehicle = Vehicle.objects.get(id=vehicle_id)
            existing = VehicleAssignment.objects.filter(vehicle=vehicle, is_current=True).first()
            if existing:
                existing.is_current = False
                existing.unassigned_at = timezone.now()
                existing.save(update_fields=['is_current', 'unassigned_at', 'updated_at'])
            
            assignment = VehicleAssignment.objects.create(
                vehicle=vehicle,
                driver=driver,
                assignment_type=assignment_type,
                purpose=purpose,
                route=route,
                start_odometer=vehicle.odometer_reading_km,
                authorized_by=authorized_by,
            )
            vehicle.assigned_driver = driver
            vehicle.current_location = driver.work_email if hasattr(driver, 'work_email') else ''
            vehicle.save(update_fields=['assigned_driver', 'current_location', 'updated_at'])
            return assignment

    @classmethod
    def unassign_driver(cls, assignment_id) -> VehicleAssignment:
        with transaction.atomic():
            assignment = VehicleAssignment.objects.get(id=assignment_id)
            assignment.is_current = False
            assignment.unassigned_at = timezone.now()
            if assignment.start_odometer:
                assignment.end_odometer = assignment.vehicle.odometer_reading_km
                distance = assignment.end_odometer - assignment.start_odometer
                assignment.distance_covered_km = max(Decimal('0.00'), distance)
            assignment.save(update_fields=['is_current', 'unassigned_at', 'end_odometer', 'distance_covered_km', 'updated_at'])
            assignment.vehicle.assigned_driver = None
            assignment.vehicle.save(update_fields=['assigned_driver', 'updated_at'])
            return assignment

    @classmethod
    def update_odometer(cls, vehicle_id, new_odometer_km) -> Vehicle:
        with transaction.atomic():
            vehicle = Vehicle.objects.get(id=vehicle_id)
            vehicle.odometer_reading_km = new_odometer_km
            vehicle.save(update_fields=['odometer_reading_km', 'updated_at'])
            return vehicle

    @classmethod
    def retire_vehicle(cls, vehicle_id, reason='') -> Vehicle:
        with transaction.atomic():
            vehicle = Vehicle.objects.get(id=vehicle_id)
            vehicle.status = VehicleStatus.RETIRED
            vehicle.notes = (vehicle.notes + f"\nRetired: {reason}").strip()
            vehicle.save(update_fields=['status', 'notes', 'updated_at'])
            VehicleAssignment.objects.filter(vehicle=vehicle, is_current=True).update(is_current=False, unassigned_at=timezone.now())
            return vehicle

    @classmethod
    def get_fleet_summary(cls, company) -> dict:
        vehicles = Vehicle.objects.filter(company=company, is_deleted=False)
        total = vehicles.count()
        active = vehicles.filter(status=VehicleStatus.ACTIVE).count()
        under_maintenance = vehicles.filter(status=VehicleStatus.UNDER_MAINTENANCE).count()
        inactive = vehicles.filter(status=VehicleStatus.INACTIVE).count()
        retired = vehicles.filter(status=VehicleStatus.RETIRED).count()
        
        by_type = dict(
            vehicles.values('vehicle_type__vehicle_category').annotate(count=Count('id')).values_list('vehicle_type__vehicle_category', 'count')
        )
        
        service_due = vehicles.filter(status=VehicleStatus.ACTIVE, is_deleted=False).filter(
            Q(next_service_due_date__lte=timezone.now().date()) | Q(next_service_due_km__lte=F('odometer_reading_km'))
        ).count()
        
        total_value = vehicles.aggregate(total=Sum('current_market_value'))['total'] or Decimal('0.00')
        
        return {
            'total_vehicles': total,
            'active': active,
            'under_maintenance': under_maintenance,
            'inactive': inactive,
            'retired': retired,
            'by_type': by_type,
            'service_due': service_due,
            'total_fleet_value': total_value.quantize(Decimal('0.01')),
        }


class MaintenanceService:
    """
    Service for maintenance scheduling, execution tracking, and cost analysis.
    """

    @classmethod
    def create_schedule(cls, company, branch, schedule_name, maintenance_type, description,
                         vehicle=None, vehicle_type=None, frequency='monthly', **kwargs) -> MaintenanceSchedule:
        with transaction.atomic():
            schedule = MaintenanceSchedule.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                vehicle_type=vehicle_type,
                schedule_name=schedule_name,
                maintenance_type=maintenance_type,
                description=description,
                frequency=frequency,
                **kwargs
            )
            if schedule.frequency_days:
                schedule.next_due_date = timezone.now().date() + timedelta(days=schedule.frequency_days)
                schedule.save(update_fields=['next_due_date', 'updated_at'])
            return schedule

    @classmethod
    def create_maintenance_record(cls, company, branch, vehicle, record_number, work_description,
                                   scheduled_date=None, odometer_at_service=None, **kwargs) -> MaintenanceRecord:
        with transaction.atomic():
            record = MaintenanceRecord.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                record_number=record_number,
                work_description=work_description,
                scheduled_date=scheduled_date,
                odometer_at_service=odometer_at_service,
                **kwargs
            )
            parts_cost = record.parts_cost or Decimal('0.00')
            labor_cost = record.labor_cost or Decimal('0.00')
            other_cost = record.other_cost or Decimal('0.00')
            record.total_cost = parts_cost + labor_cost + other_cost
            record.save(update_fields=['total_cost', 'updated_at'])
            return record

    @classmethod
    def complete_maintenance(cls, record_id, completed_at=None, next_due_km=None, next_due_date=None,
                              parts_replaced='', total_cost=None) -> MaintenanceRecord:
        with transaction.atomic():
            record = MaintenanceRecord.objects.get(id=record_id)
            if record.status != 'completed':
                record.status = 'completed'
                record.completed_at = completed_at or timezone.now()
                record.parts_replaced = parts_replaced or record.parts_replaced
                if total_cost is not None:
                    record.total_cost = total_cost
                if next_due_km:
                    record.next_service_due_km = next_due_km
                    record.vehicle.next_service_due_km = next_due_km
                if next_due_date:
                    record.next_service_due_date = next_due_date
                    record.vehicle.next_service_due_date = next_due_date
                record.vehicle.last_service_date = record.completed_at.date()
                record.vehicle.last_service_odometer = record.odometer_at_service
                record.vehicle.save(update_fields=['last_service_date', 'last_service_odometer', 'next_service_due_km', 'next_service_due_date', 'updated_at'])
                record.save()
            return record

    @classmethod
    def get_overdue_maintenance(cls, company) -> list:
        today = timezone.now().date()
        return list(
            MaintenanceSchedule.objects.filter(company=company, is_active=True)
            .filter(Q(next_due_date__lt=today) | Q(next_due_date__isnull=False))
            .filter(Q(next_due_odometer__isnull=True) | Q(next_due_odometer__lte=F('vehicle__odometer_reading_km')))
            .select_related('vehicle', 'vehicle_type')
            .order_by('next_due_date')[:100]
        )

    @classmethod
    def get_maintenance_cost_analysis(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=90))
        end = end_date or today
        
        qs = MaintenanceRecord.objects.filter(company=company, completed_at__date__range=[start, end], status='completed')
        total_cost = qs.aggregate(total=Sum('total_cost'))['total'] or Decimal('0.00')
        by_type = dict(
            qs.values('maintenance_type').annotate(total=Sum('total_cost'), count=Count('id')).values_list('maintenance_type', 'total', 'count')
        )
        by_vehicle = dict(
            qs.values('vehicle__vehicle_id').annotate(total=Sum('total_cost'), count=Count('id')).order_by('-total')[:10]
            .values_list('vehicle__vehicle_id', 'total', 'count')
        )
        avg_cost_per_service = (total_cost / Decimal(max(qs.count(), 1))).quantize(Decimal('0.01'))
        
        return {
            'period_start': start,
            'period_end': end,
            'total_maintenance_cost': total_cost.quantize(Decimal('0.01')),
            'total_services': qs.count(),
            'average_cost_per_service': avg_cost_per_service,
            'by_type': by_type,
            'top_vehicles_by_cost': by_vehicle,
        }


class FuelLogService:
    """
    Service for fuel logging, economy calculation, and cost tracking.
    """

    @classmethod
    def create_fuel_log(cls, company, branch, vehicle, log_number, odometer_reading_km, quantity_liters,
                         unit_price, log_date=None, **kwargs) -> FuelLog:
        with transaction.atomic():
            log = FuelLog.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                log_number=log_number,
                log_date=log_date or timezone.now().date(),
                odometer_reading_km=odometer_reading_km,
                quantity_liters=quantity_liters,
                unit_price=unit_price,
                total_cost=(Decimal(quantity_liters) * Decimal(unit_price)).quantize(Decimal('0.01')),
                **kwargs
            )
            previous_log = FuelLog.objects.filter(vehicle=vehicle, log_date__lt=log.log_date).order_by('-log_date', '-odometer_reading_km').first()
            if previous_log and previous_log.odometer_reading_km:
                log.previous_odometer = previous_log.odometer_reading_km
                log.distance_since_last = max(Decimal('0.00'), log.odometer_reading_km - previous_log.odometer_reading_km)
                if quantity_liters > 0:
                    log.fuel_economy = (log.distance_since_last / Decimal(quantity_liters)).quantize(Decimal('0.01'))
            log.save(update_fields=['previous_odometer', 'distance_since_last', 'fuel_economy', 'updated_at'])
            return log

    @classmethod
    def get_fuel_efficiency_report(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=30))
        end = end_date or today
        
        qs = FuelLog.objects.filter(company=company, log_date__range=[start, end])
        total_liters = qs.aggregate(total=Sum('quantity_liters'))['total'] or Decimal('0.00')
        total_cost = qs.aggregate(total=Sum('total_cost'))['total'] or Decimal('0.00')
        total_distance = qs.aggregate(total=Sum('distance_since_last'))['total'] or Decimal('0.00')
        
        avg_fuel_economy = (total_distance / max(total_liters, Decimal('0.01'))).quantize(Decimal('0.01'))
        
        by_vehicle = dict(
            qs.values('vehicle__vehicle_id').annotate(
                total_liters=Sum('quantity_liters'),
                total_cost=Sum('total_cost'),
                avg_economy=Avg('fuel_economy'),
            ).values_list('vehicle__vehicle_id', 'total_liters', 'total_cost', 'avg_economy')
        )
        
        by_fuel_type = dict(
            qs.values('fuel_type').annotate(
                total_liters=Sum('quantity_liters'),
                total_cost=Sum('total_cost'),
            ).values_list('fuel_type', 'total_liters', 'total_cost')
        )
        
        return {
            'period_start': start,
            'period_end': end,
            'total_fuel_cost': total_cost.quantize(Decimal('0.01')),
            'total_liters': total_liters.quantize(Decimal('0.01')),
            'average_fuel_economy': avg_fuel_economy,
            'by_vehicle': by_vehicle,
            'by_fuel_type': by_fuel_type,
        }


class InsuranceService:
    """
    Service for insurance policy management, renewal tracking, and claims.
    """

    @classmethod
    def create_policy(cls, company, vehicle, policy_number, provider, insurance_type, coverage_amount,
                       premium_amount, start_date, expiry_date, **kwargs) -> InsurancePolicy:
        with transaction.atomic():
            policy = InsurancePolicy.objects.create(
                company=company,
                vehicle=vehicle,
                policy_number=policy_number,
                provider=provider,
                insurance_type=insurance_type,
                coverage_amount=coverage_amount,
                premium_amount=premium_amount,
                start_date=start_date,
                expiry_date=expiry_date,
                **kwargs
            )
            return policy

    @classmethod
    def check_expiring_policies(cls, company, days_ahead=30) -> list:
        deadline = timezone.now().date() + timedelta(days=days_ahead)
        return list(
            InsurancePolicy.objects.filter(company=company, status='active')
            .filter(expiry_date__lte=deadline)
            .select_related('vehicle')
            .order_by('expiry_date')
        )

    @classmethod
    def renew_policy(cls, policy_id, new_policy_number, new_expiry_date, new_premium_amount=None) -> InsurancePolicy:
        with transaction.atomic():
            old_policy = InsurancePolicy.objects.get(id=policy_id)
            old_policy.status = 'expired'
            old_policy.is_renewed = True
            old_policy.renewal_policy_number = new_policy_number
            old_policy.save(update_fields=['status', 'is_renewed', 'renewal_policy_number', 'updated_at'])
            
            new_policy = InsurancePolicy.objects.create(
                company=old_policy.company,
                vehicle=old_policy.vehicle,
                policy_number=new_policy_number,
                insurance_type=old_policy.insurance_type,
                provider=old_policy.provider,
                coverage_amount=old_policy.coverage_amount,
                premium_amount=new_premium_amount or old_policy.premium_amount,
                start_date=timezone.now().date(),
                expiry_date=new_expiry_date,
                deductible_amount=old_policy.deductible_amount,
                coverage_details=old_policy.coverage_details,
            )
            return new_policy

    @classmethod
    def get_insurance_summary(cls, company) -> dict:
        policies = InsurancePolicy.objects.filter(company=company)
        active = policies.filter(status='active').count()
        expiring_soon = len(cls.check_expiring_policies(company, days_ahead=30))
        expired = policies.filter(status='expired').count()
        total_coverage = policies.filter(status='active').aggregate(total=Sum('coverage_amount'))['total'] or Decimal('0.00')
        total_premium = policies.filter(status='active').aggregate(total=Sum('premium_amount'))['total'] or Decimal('0.00')
        
        return {
            'total_policies': policies.count(),
            'active': active,
            'expiring_soon_30_days': expiring_soon,
            'expired': expired,
            'total_coverage_amount': total_coverage.quantize(Decimal('0.01')),
            'total_annual_premium': total_premium.quantize(Decimal('0.01')),
        }


class VehicleInspectionService:
    """
    Service for vehicle condition inspections and defect tracking.
    """

    @classmethod
    def create_inspection(cls, company, branch, vehicle, inspection_type, driver=None, **kwargs) -> VehicleInspection:
        with transaction.atomic():
            today = timezone.now().date()
            count_today = VehicleInspection.objects.filter(inspection_date=today).count() + 1
            inspection_number = f"VI-{today.strftime('%Y%m%d')}-{count_today:04d}"
            inspection = VehicleInspection.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                inspection_number=inspection_number,
                inspection_type=inspection_type,
                driver=driver,
                **kwargs
            )
            return inspection

    @classmethod
    def complete_inspection(cls, inspection_id, result, checklist=None, defects_found='', corrective_actions='', inspector=None) -> VehicleInspection:
        with transaction.atomic():
            inspection = VehicleInspection.objects.get(id=inspection_id)
            inspection.result = result
            inspection.checklist = checklist or inspection.checklist
            inspection.defects_found = defects_found
            inspection.corrective_actions = corrective_actions
            inspection.is_completed = True
            if inspector:
                inspection.inspector = inspector
            inspection.save(update_fields=['result', 'checklist', 'defects_found', 'corrective_actions', 'is_completed', 'inspector', 'updated_at'])
            return inspection

    @classmethod
    def get_failed_inspections(cls, company) -> list:
        return list(
            VehicleInspection.objects.filter(company=company, result='fail', is_completed=True, is_deleted=False)
            .select_related('vehicle', 'driver', 'inspector')
            .order_by('-inspection_date')[:50]
        )


class IncidentReportService:
    """
    Service for incident reporting, investigation, and claims management.
    """

    @classmethod
    def create_incident_report(cls, company, branch, vehicle, incident_type, severity, description,
                                incident_date=None, driver=None, **kwargs) -> IncidentReport:
        with transaction.atomic():
            today = timezone.now().date()
            count_today = IncidentReport.objects.filter(created_at__date=today).count() + 1
            incident_number = f"INC-{today.strftime('%Y%m%d')}-{count_today:04d}"
            incident = IncidentReport.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                incident_number=incident_number,
                incident_type=incident_type,
                severity=severity,
                description=description,
                incident_date=incident_date or timezone.now().date(),
                driver=driver,
                **kwargs
            )
            if severity == SeverityLevel.CRITICAL:
                from apps.notifications.services import NotificationService
                from django.contrib.auth import get_user_model
                User = get_user_model()
                fleet_managers = User.objects.filter(groups__name='Fleet Managers', is_active=True)
                for user in fleet_managers:
                    NotificationService.send_notification(
                        recipient=user,
                        title=f"Critical Fleet Incident: {incident.incident_number}",
                        message=f"Critical incident reported for {vehicle.vehicle_id}: {incident_type}. Immediate action required.",
                        category='error',
                        link_url=f"/fleet/incidents/{incident.id}/"
                    )
            return incident

    @classmethod
    def file_insurance_claim(cls, incident_id, claim_number, insurance_settlement_amount=Decimal('0.00')) -> IncidentReport:
        with transaction.atomic():
            incident = IncidentReport.objects.get(id=incident_id)
            incident.insurance_claim_filed = True
            incident.insurance_claim_number = claim_number
            incident.insurance_settlement_amount = insurance_settlement_amount
            incident.status = 'insurance_claim'
            incident.save(update_fields=['insurance_claim_filed', 'insurance_claim_number', 'insurance_settlement_amount', 'status', 'updated_at'])
            return incident

    @classmethod
    def close_incident(cls, incident_id, root_cause='', corrective_actions='', closed_by=None) -> IncidentReport:
        with transaction.atomic():
            incident = IncidentReport.objects.get(id=incident_id)
            incident.status = 'closed'
            incident.root_cause = root_cause
            incident.corrective_actions = corrective_actions
            incident.closed_at = timezone.now()
            incident.closed_by = closed_by
            incident.save(update_fields=['status', 'root_cause', 'corrective_actions', 'closed_at', 'closed_by', 'updated_at'])
            return incident

    @classmethod
    def get_incident_trends(cls, company, start_date=None, end_date=None) -> dict:
        today = timezone.now().date()
        start = start_date or (today - timedelta(days=90))
        end = end_date or today
        
        qs = IncidentReport.objects.filter(company=company, incident_date__range=[start, end])
        total = qs.count()
        by_type = dict(qs.values('incident_type').annotate(count=Count('id')).values_list('incident_type', 'count'))
        by_severity = dict(qs.values('severity').annotate(count=Count('id')).values_list('severity', 'count'))
        by_month = dict(
            qs.extra({'month': "strftime('%Y-%m', incident_date)"})
            .values('month')
            .annotate(count=Count('id'))
            .values_list('month', 'count')
        )
        total_repair_cost = qs.aggregate(total=Sum('actual_repair_cost'))['total'] or Decimal('0.00')
        
        return {
            'period_start': start,
            'period_end': end,
            'total_incidents': total,
            'by_type': by_type,
            'by_severity': by_severity,
            'by_month': by_month,
            'total_repair_cost': total_repair_cost.quantize(Decimal('0.01')),
        }


class TireService:
    """
    Service for tire inventory, rotation scheduling, and wear monitoring.
    """

    @classmethod
    def install_tire(cls, company, branch, vehicle, serial_number, brand, model, size, position,
                      new_tread_depth_mm=Decimal('8.00'), purchase_date=None, **kwargs) -> TireInventory:
        with transaction.atomic():
            tire = TireInventory.objects.create(
                company=company,
                branch=branch,
                vehicle=vehicle,
                serial_number=serial_number,
                brand=brand,
                model=model,
                size=size,
                position=position,
                new_tread_depth_mm=new_tread_depth_mm,
                current_tread_depth_mm=new_tread_depth_mm,
                purchase_date=purchase_date or timezone.now().date(),
                **kwargs
            )
            return tire

    @classmethod
    def record_rotation(cls, tire_id, new_position, rotation_date=None, odometer_km=None) -> TireInventory:
        with transaction.atomic():
            tire = TireInventory.objects.get(id=tire_id)
            tire.last_rotation_date = rotation_date or timezone.now().date()
            tire.last_rotation_odometer = odometer_km or tire.vehicle.odometer_reading_km
            tire.position = new_position
            tire.save(update_fields=['last_rotation_date', 'last_rotation_odometer', 'position', 'updated_at'])
            return tire

    @classmethod
    def update_tread_depth(cls, tire_id, current_tread_depth_mm) -> TireInventory:
        with transaction.atomic():
            tire = TireInventory.objects.get(id=tire_id)
            tire.current_tread_depth_mm = current_tread_depth_mm
            tire.mileage_on_tire_km = tire.vehicle.odometer_reading_km - (tire.last_rotation_odometer or Decimal('0.00'))
            tire.save(update_fields=['current_tread_depth_mm', 'mileage_on_tire_km', 'updated_at'])
            if tire.is_worn_out and not tire.is_retired:
                tire.is_retired = True
                tire.retired_date = timezone.now().date()
                tire.retired_reason = 'Tread depth below minimum'
                tire.save(update_fields=['is_retired', 'retired_date', 'retired_reason', 'updated_at'])
            return tire

    @classmethod
    def get_worn_tires(cls, company) -> list:
        return list(
            TireInventory.objects.filter(company=company, is_retired=False)
            .filter(current_tread_depth_mm__lte=F('minimum_tread_depth_mm'))
            .select_related('vehicle')
            .order_by('current_tread_depth_mm')
        )
