from django.urls import path
from . import views

app_name = 'payroll'

urlpatterns = [
    # Payroll Periods & Batches
    path('', views.PayrollPeriodListView.as_view(), name='payroll_list'),
    path('create/', views.PayrollPeriodCreateView.as_view(), name='payroll_create'),
    path('<int:pk>/', views.PayrollPeriodDetailView.as_view(), name='payroll_detail'),
    path('<int:pk>/process/', views.ProcessPayrollBatchView.as_view(), name='payroll_process'),
    path('<int:pk>/disburse/', views.DisbursePayrollBatchView.as_view(), name='payroll_disburse'),

    # Payslips
    path('payslips/<int:pk>/', views.PayslipDetailView.as_view(), name='payslip_detail'),
    path('my-payslips/', views.MyPayslipsView.as_view(), name='my_payslips'),

    # Salary Structures
    path('structures/', views.SalaryStructureListView.as_view(), name='structure_list'),
    path('structures/create/', views.SalaryStructureCreateView.as_view(), name='structure_create'),
    path('structures/<int:pk>/edit/', views.SalaryStructureUpdateView.as_view(), name='structure_edit'),

    # Salary Components
    path('components/', views.SalaryComponentListView.as_view(), name='component_list'),
    path('components/create/', views.SalaryComponentCreateView.as_view(), name='component_create'),
    path('components/<int:pk>/edit/', views.SalaryComponentUpdateView.as_view(), name='component_edit'),
]
