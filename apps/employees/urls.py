from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    path('', views.EmployeeListView.as_view(), name='employee_list'),
    path('create/', views.EmployeeCreateView.as_view(), name='employee_create'),
    path('org-chart/', views.OrgChartView.as_view(), name='org_chart'),
    path('<int:pk>/', views.EmployeeDetailView.as_view(), name='employee_detail'),
    path('<int:pk>/edit/', views.EmployeeUpdateView.as_view(), name='employee_edit'),
    path('<int:pk>/add-contact/', views.AddEmergencyContactView.as_view(), name='add_contact'),
    path('<int:pk>/add-document/', views.AddEmployeeDocumentView.as_view(), name='add_document'),
]
