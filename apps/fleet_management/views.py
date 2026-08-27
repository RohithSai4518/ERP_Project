from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Count, Avg, Sum, F
from apps.organization.models import Company, Branch
from apps.employees.models import Employee
from .models import (
    VehicleTypeModel, Vehicle, VehicleAssignment, MaintenanceSchedule,
    MaintenanceRecord, FuelLog, InsurancePolicy, VehicleInspection,
    IncidentReport, TireInventory, VehicleStatus, MaintenanceType,
    IncidentType
)
from .services import (
    VehicleService, MaintenanceService, FuelLogService, InsuranceService,
    VehicleInspectionService, IncidentReportService, TireService
)


class VehicleTypeListView(LoginRequiredMixin, ListView):
    model = VehicleTypeModel
    template_name = 'fleet_management/vehicle_type_list.html'
    context_object_name = 'vehicle_types'
    paginate_by = 25

    def get_queryset(self):
        return VehicleTypeModel.objects.filter(is_deleted=False).order_by('name')


class VehicleTypeDetailView(LoginRequiredMixin, DetailView):
    model = VehicleTypeModel
    template_name = 'fleet_management/vehicle_type_detail.html'
    context_object_name = 'vehicle_type'


class VehicleListView(LoginRequiredMixin, ListView):
    model = Vehicle
    template_name = 'fleet_management/vehicle_list.html'
    context_object_name = 'vehicles'
    paginate_by = 25

    def get_queryset(self):
        return Vehicle.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle_type', 'assigned_driver').order_by('vehicle_id')


class VehicleDetailView(LoginRequiredMixin, DetailView):
    model = Vehicle
    template_name = 'fleet_management/vehicle_detail.html'
    context_object_name = 'vehicle'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['maintenance_records'] = self.object.maintenance_records.select_related('schedule').order_by('-scheduled_date')[:20]
        ctx['fuel_logs'] = self.object.fuel_logs.order_by('-log_date')[:20]
        ctx['inspections'] = self.object.inspections.order_by('-inspection_date')[:10]
        ctx['incidents'] = self.object.incident_reports.order_by('-incident_date')[:10]
        return ctx


class VehicleCreateView(LoginRequiredMixin, CreateView):
    model = Vehicle
    template_name = 'fleet_management/vehicle_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:vehicle_list')

    def form_valid(self, form):
        vehicle = form.save()
        messages.success(self.request, f"Vehicle '{vehicle.vehicle_id}' registered successfully.")
        return redirect('fleet_management:vehicle_detail', pk=vehicle.pk)


class AssignDriverView(LoginRequiredMixin, View):
    template_name = 'fleet_management/assign_driver.html'

    def get(self, request, pk):
        vehicle = get_object_or_404(Vehicle, pk=pk, is_deleted=False)
        drivers = Employee.objects.filter(company=vehicle.company, status='active').order_by('employee_id')
        return render(request, self.template_name, {'vehicle': vehicle, 'drivers': drivers})

    def post(self, request, pk):
        vehicle = get_object_or_404(Vehicle, pk=pk, is_deleted=False)
        driver_id = request.POST.get('driver_id')
        assignment_type = request.POST.get('assignment_type', 'temporary')
        purpose = request.POST.get('purpose', '')
        route = request.POST.get('route', '')
        driver = get_object_or_404(Employee, id=driver_id)
        VehicleService.assign_driver(vehicle.id, driver, assignment_type=assignment_type, purpose=purpose, route=route, authorized_by=request.user)
        messages.success(request, f"Driver {driver.get_full_name()} assigned to {vehicle.vehicle_id}.")
        return redirect('fleet_management:vehicle_detail', pk=pk)


class UnassignDriverView(LoginRequiredMixin, View):
    def post(self, request, pk):
        assignment = get_object_or_404(VehicleAssignment, pk=pk, is_current=True)
        VehicleService.unassign_driver(assignment.id)
        messages.success(request, "Driver unassigned successfully.")
        return redirect('fleet_management:vehicle_detail', pk=assignment.vehicle.pk)


class UpdateOdometerView(LoginRequiredMixin, View):
    def post(self, request, pk):
        new_odometer = request.POST.get('new_odometer_km')
        vehicle = get_object_or_404(Vehicle, pk=pk, is_deleted=False)
        VehicleService.update_odometer(vehicle.id, Decimal(new_odometer))
        messages.success(request, f"Odometer updated to {new_odometer} km.")
        return redirect('fleet_management:vehicle_detail', pk=pk)


class MaintenanceScheduleListView(LoginRequiredMixin, ListView):
    model = MaintenanceSchedule
    template_name = 'fleet_management/maintenance_schedule_list.html'
    context_object_name = 'schedules'
    paginate_by = 25

    def get_queryset(self):
        return MaintenanceSchedule.objects.filter(is_active=True).select_related('company', 'branch', 'vehicle', 'vehicle_type').order_by('next_due_date')


class MaintenanceScheduleDetailView(LoginRequiredMixin, DetailView):
    model = MaintenanceSchedule
    template_name = 'fleet_management/maintenance_schedule_detail.html'
    context_object_name = 'schedule'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['records'] = self.object.records.select_related('vehicle', 'technician').order_by('-completed_at')[:20]
        return ctx


class MaintenanceScheduleCreateView(LoginRequiredMixin, CreateView):
    model = MaintenanceSchedule
    template_name = 'fleet_management/maintenance_schedule_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:maintenance_schedule_list')

    def form_valid(self, form):
        schedule = form.save()
        messages.success(self.request, f"Maintenance schedule '{schedule.schedule_name}' created.")
        return redirect('fleet_management:maintenance_schedule_detail', pk=schedule.pk)


class MaintenanceRecordListView(LoginRequiredMixin, ListView):
    model = MaintenanceRecord
    template_name = 'fleet_management/maintenance_record_list.html'
    context_object_name = 'records'
    paginate_by = 25

    def get_queryset(self):
        return MaintenanceRecord.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle', 'technician').order_by('-scheduled_date')


class MaintenanceRecordDetailView(LoginRequiredMixin, DetailView):
    model = MaintenanceRecord
    template_name = 'fleet_management/maintenance_record_detail.html'
    context_object_name = 'record'


class MaintenanceRecordCreateView(LoginRequiredMixin, CreateView):
    model = MaintenanceRecord
    template_name = 'fleet_management/maintenance_record_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:maintenance_record_list')

    def form_valid(self, form):
        record = form.save(commit=False)
        today = timezone.now().date()
        count_today = MaintenanceRecord.objects.filter(created_at__date=today).count() + 1
        record.record_number = f"MR-{today.strftime('%Y%m%d')}-{count_today:04d}"
        parts_cost = record.parts_cost or Decimal('0.00')
        labor_cost = record.labor_cost or Decimal('0.00')
        other_cost = record.other_cost or Decimal('0.00')
        record.total_cost = parts_cost + labor_cost + other_cost
        record.save()
        messages.success(self.request, f"Maintenance record '{record.record_number}' created.")
        return redirect('fleet_management:maintenance_record_detail', pk=record.pk)


class CompleteMaintenanceView(LoginRequiredMixin, View):
    def post(self, request, pk):
        next_due_km = request.POST.get('next_due_km')
        next_due_date = request.POST.get('next_due_date')
        parts_replaced = request.POST.get('parts_replaced', '')
        MaintenanceService.complete_maintenance(
            record_id=pk,
            next_due_km=Decimal(next_due_km) if next_due_km else None,
            next_due_date=next_due_date or None,
            parts_replaced=parts_replaced,
        )
        messages.success(request, "Maintenance completed successfully.")
        return redirect('fleet_management:maintenance_record_detail', pk=pk)


class FuelLogListView(LoginRequiredMixin, ListView):
    model = FuelLog
    template_name = 'fleet_management/fuel_log_list.html'
    context_object_name = 'fuel_logs'
    paginate_by = 25

    def get_queryset(self):
        return FuelLog.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle', 'driver').order_by('-log_date')


class FuelLogDetailView(LoginRequiredMixin, DetailView):
    model = FuelLog
    template_name = 'fleet_management/fuel_log_detail.html'
    context_object_name = 'fuel_log'


class FuelLogCreateView(LoginRequiredMixin, CreateView):
    model = FuelLog
    template_name = 'fleet_management/fuel_log_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:fuel_log_list')

    def form_valid(self, form):
        log = form.save(commit=False)
        today = timezone.now().date()
        count_today = FuelLog.objects.filter(log_date=today).count() + 1
        log.log_number = f"FL-{today.strftime('%Y%m%d')}-{count_today:04d}"
        log.total_cost = (log.quantity_liters * log.unit_price).quantize(Decimal('0.01'))
        log.save()
        messages.success(self.request, f"Fuel log '{log.log_number}' created.")
        return redirect('fleet_management:fuel_log_detail', pk=log.pk)


class InsurancePolicyListView(LoginRequiredMixin, ListView):
    model = InsurancePolicy
    template_name = 'fleet_management/insurance_policy_list.html'
    context_object_name = 'policies'
    paginate_by = 25

    def get_queryset(self):
        return InsurancePolicy.objects.filter(is_deleted=False).select_related('company', 'vehicle').order_by('-expiry_date')


class InsurancePolicyDetailView(LoginRequiredMixin, DetailView):
    model = InsurancePolicy
    template_name = 'fleet_management/insurance_policy_detail.html'
    context_object_name = 'policy'


class InsurancePolicyCreateView(LoginRequiredMixin, CreateView):
    model = InsurancePolicy
    template_name = 'fleet_management/insurance_policy_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:insurance_policy_list')

    def form_valid(self, form):
        policy = form.save()
        messages.success(self.request, f"Insurance policy '{policy.policy_number}' created.")
        return redirect('fleet_management:insurance_policy_detail', pk=policy.pk)


class VehicleInspectionListView(LoginRequiredMixin, ListView):
    model = VehicleInspection
    template_name = 'fleet_management/vehicle_inspection_list.html'
    context_object_name = 'inspections'
    paginate_by = 25

    def get_queryset(self):
        return VehicleInspection.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle', 'driver', 'inspector').order_by('-inspection_date')


class VehicleInspectionDetailView(LoginRequiredMixin, DetailView):
    model = VehicleInspection
    template_name = 'fleet_management/vehicle_inspection_detail.html'
    context_object_name = 'inspection'


class VehicleInspectionCreateView(LoginRequiredMixin, CreateView):
    model = VehicleInspection
    template_name = 'fleet_management/vehicle_inspection_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:vehicle_inspection_list')

    def form_valid(self, form):
        inspection = form.save(commit=False)
        today = timezone.now().date()
        count_today = VehicleInspection.objects.filter(inspection_date=today).count() + 1
        inspection.inspection_number = f"VI-{today.strftime('%Y%m%d')}-{count_today:04d}"
        inspection.save()
        messages.success(self.request, f"Vehicle inspection '{inspection.inspection_number}' created.")
        return redirect('fleet_management:vehicle_inspection_detail', pk=inspection.pk)


class IncidentReportListView(LoginRequiredMixin, ListView):
    model = IncidentReport
    template_name = 'fleet_management/incident_report_list.html'
    context_object_name = 'incidents'
    paginate_by = 25

    def get_queryset(self):
        return IncidentReport.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle', 'driver', 'closed_by').order_by('-incident_date')


class IncidentReportDetailView(LoginRequiredMixin, DetailView):
    model = IncidentReport
    template_name = 'fleet_management/incident_report_detail.html'
    context_object_name = 'incident'


class IncidentReportCreateView(LoginRequiredMixin, CreateView):
    model = IncidentReport
    template_name = 'fleet_management/incident_report_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:incident_report_list')

    def form_valid(self, form):
        incident = form.save(commit=False)
        today = timezone.now().date()
        count_today = IncidentReport.objects.filter(created_at__date=today).count() + 1
        incident.incident_number = f"INC-{today.strftime('%Y%m%d')}-{count_today:04d}"
        incident.save()
        messages.success(self.request, f"Incident report '{incident.incident_number}' created.")
        return redirect('fleet_management:incident_report_detail', pk=incident.pk)


class TireInventoryListView(LoginRequiredMixin, ListView):
    model = TireInventory
    template_name = 'fleet_management/tire_inventory_list.html'
    context_object_name = 'tires'
    paginate_by = 25

    def get_queryset(self):
        return TireInventory.objects.filter(is_deleted=False).select_related('company', 'branch', 'vehicle').order_by('vehicle', 'position')


class TireInventoryDetailView(LoginRequiredMixin, DetailView):
    model = TireInventory
    template_name = 'fleet_management/tire_inventory_detail.html'
    context_object_name = 'tire'


class TireInventoryCreateView(LoginRequiredMixin, CreateView):
    model = TireInventory
    template_name = 'fleet_management/tire_inventory_form.html'
    fields = '__all__'
    success_url = reverse_lazy('fleet_management:tire_inventory_list')

    def form_valid(self, form):
        tire = form.save()
        messages.success(self.request, f"Tire record created for {tire.vehicle.vehicle_id}.")
        return redirect('fleet_management:tire_inventory_detail', pk=tire.pk)


class FleetDashboardView(LoginRequiredMixin, View):
    template_name = 'fleet_management/dashboard.html'

    def get(self, request):
        company = Company.objects.first()
        dashboard_data = {}
        if company:
            dashboard_data['fleet_summary'] = VehicleService.get_fleet_summary(company)
            dashboard_data['maintenance_analysis'] = MaintenanceService.get_maintenance_cost_analysis(company)
            dashboard_data['fuel_efficiency'] = FuelLogService.get_fuel_efficiency_report(company)
            dashboard_data['insurance_summary'] = InsuranceService.get_insurance_summary(company)
            dashboard_data['incident_trends'] = IncidentReportService.get_incident_trends(company)
            dashboard_data['overdue_maintenance'] = len(MaintenanceService.get_overdue_maintenance(company))
            dashboard_data['expiring_insurance'] = len(InsuranceService.check_expiring_policies(company, days_ahead=30))
            dashboard_data['worn_tires'] = len(TireService.get_worn_tires(company))
        return render(request, self.template_name, {'dashboard': dashboard_data})
