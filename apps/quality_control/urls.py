from django.urls import path
from . import views

app_name = 'quality_control'

urlpatterns = [
    path('dashboard/', views.QualityDashboardView.as_view(), name='dashboard'),
    path('spc-analysis/', views.SPCAnalysisView.as_view(), name='spc_analysis'),
    
    path('inspection-plans/', views.InspectionPlanListView.as_view(), name='inspection_plan_list'),
    path('inspection-plans/create/', views.InspectionPlanCreateView.as_view(), name='inspection_plan_create'),
    path('inspection-plans/<int:pk>/', views.InspectionPlanDetailView.as_view(), name='inspection_plan_detail'),
    
    path('checks/', views.QualityCheckListView.as_view(), name='quality_check_list'),
    path('checks/create/', views.QualityCheckCreateView.as_view(), name='quality_check_create'),
    path('checks/<int:pk>/', views.QualityCheckDetailView.as_view(), name='quality_check_detail'),
    path('checks/<int:pk>/start/', views.StartInspectionView.as_view(), name='start_inspection'),
    path('checks/<int:pk>/complete/', views.CompleteInspectionView.as_view(), name='complete_inspection'),
    
    path('non-conformances/', views.NonConformanceListView.as_view(), name='non_conformance_list'),
    path('non-conformances/create/', views.NonConformanceCreateView.as_view(), name='non_conformance_create'),
    path('non-conformances/<int:pk>/', views.NonConformanceDetailView.as_view(), name='non_conformance_detail'),
    path('non-conformances/<int:pk>/escalate/', views.EscalateNonConformanceView.as_view(), name='escalate_nc'),
    path('non-conformances/<int:pk>/close/', views.CloseNonConformanceView.as_view(), name='close_nc'),
    
    path('capas/', views.CAPAListView.as_view(), name='capa_list'),
    path('capas/create/', views.CAPACreateView.as_view(), name='capa_create'),
    path('capas/<int:pk>/', views.CAPADetailView.as_view(), name='capa_detail'),
    path('capas/<int:pk>/update-status/', views.UpdateCAPAStatusView.as_view(), name='update_capa_status'),
    
    path('documents/', views.DocumentControlListView.as_view(), name='document_control_list'),
    path('documents/create/', views.DocumentControlCreateView.as_view(), name='document_control_create'),
    path('documents/<int:pk>/', views.DocumentControlDetailView.as_view(), name='document_control_detail'),
    path('documents/<int:pk>/approve/', views.ApproveDocumentView.as_view(), name='approve_document'),
    
    path('equipment/', views.EquipmentCalibrationListView.as_view(), name='equipment_calibration_list'),
    path('equipment/create/', views.EquipmentCalibrationListView.as_view(), name='equipment_calibration_create'),
    path('equipment/<int:pk>/', views.EquipmentCalibrationDetailView.as_view(), name='equipment_calibration_detail'),
    path('equipment/<int:pk>/record-calibration/', views.RecordCalibrationView.as_view(), name='record_calibration'),
    
    path('complaints/', views.CustomerComplaintListView.as_view(), name='customer_complaint_list'),
    path('complaints/create/', views.CustomerComplaintCreateView.as_view(), name='customer_complaint_create'),
    path('complaints/<int:pk>/', views.CustomerComplaintDetailView.as_view(), name='customer_complaint_detail'),
]
