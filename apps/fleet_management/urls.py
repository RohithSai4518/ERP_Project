from django.urls import path
from . import views

app_name = 'fleet_management'

urlpatterns = [
    path('dashboard/', views.FleetDashboardView.as_view(), name='dashboard'),
    
    path('vehicle-types/', views.VehicleTypeListView.as_view(), name='vehicle_type_list'),
    path('vehicle-types/create/', views.VehicleTypeListView.as_view(), name='vehicle_type_create'),
    path('vehicle-types/<int:pk>/', views.VehicleTypeDetailView.as_view(), name='vehicle_type_detail'),
    
    path('vehicles/', views.VehicleListView.as_view(), name='vehicle_list'),
    path('vehicles/create/', views.VehicleCreateView.as_view(), name='vehicle_create'),
    path('vehicles/<int:pk>/', views.VehicleDetailView.as_view(), name='vehicle_detail'),
    path('vehicles/<int:pk>/assign-driver/', views.AssignDriverView.as_view(), name='assign_driver'),
    path('vehicles/<int:pk>/unassign-driver/', views.UnassignDriverView.as_view(), name='unassign_driver'),
    path('vehicles/<int:pk>/update-odometer/', views.UpdateOdometerView.as_view(), name='update_odometer'),
    
    path('maintenance/schedules/', views.MaintenanceScheduleListView.as_view(), name='maintenance_schedule_list'),
    path('maintenance/schedules/create/', views.MaintenanceScheduleCreateView.as_view(), name='maintenance_schedule_create'),
    path('maintenance/schedules/<int:pk>/', views.MaintenanceScheduleDetailView.as_view(), name='maintenance_schedule_detail'),
    
    path('maintenance/records/', views.MaintenanceRecordListView.as_view(), name='maintenance_record_list'),
    path('maintenance/records/create/', views.MaintenanceRecordCreateView.as_view(), name='maintenance_record_create'),
    path('maintenance/records/<int:pk>/', views.MaintenanceRecordDetailView.as_view(), name='maintenance_record_detail'),
    path('maintenance/records/<int:pk>/complete/', views.CompleteMaintenanceView.as_view(), name='complete_maintenance'),
    
    path('fuel-logs/', views.FuelLogListView.as_view(), name='fuel_log_list'),
    path('fuel-logs/create/', views.FuelLogCreateView.as_view(), name='fuel_log_create'),
    path('fuel-logs/<int:pk>/', views.FuelLogDetailView.as_view(), name='fuel_log_detail'),
    
    path('insurance/', views.InsurancePolicyListView.as_view(), name='insurance_policy_list'),
    path('insurance/create/', views.InsurancePolicyCreateView.as_view(), name='insurance_policy_create'),
    path('insurance/<int:pk>/', views.InsurancePolicyDetailView.as_view(), name='insurance_policy_detail'),
    
    path('inspections/', views.VehicleInspectionListView.as_view(), name='vehicle_inspection_list'),
    path('inspections/create/', views.VehicleInspectionCreateView.as_view(), name='vehicle_inspection_create'),
    path('inspections/<int:pk>/', views.VehicleInspectionDetailView.as_view(), name='vehicle_inspection_detail'),
    
    path('incidents/', views.IncidentReportListView.as_view(), name='incident_report_list'),
    path('incidents/create/', views.IncidentReportCreateView.as_view(), name='incident_report_create'),
    path('incidents/<int:pk>/', views.IncidentReportDetailView.as_view(), name='incident_report_detail'),
    
    path('tires/', views.TireInventoryListView.as_view(), name='tire_inventory_list'),
    path('tires/create/', views.TireInventoryCreateView.as_view(), name='tire_inventory_create'),
    path('tires/<int:pk>/', views.TireInventoryDetailView.as_view(), name='tire_inventory_detail'),
]
