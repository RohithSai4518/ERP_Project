from django.urls import path
from . import views

app_name = 'organization'

urlpatterns = [
    # Companies
    path('companies/', views.CompanyListView.as_view(), name='company_list'),
    path('companies/<int:pk>/', views.CompanyDetailView.as_view(), name='company_detail'),
    path('companies/<int:pk>/edit/', views.CompanyUpdateView.as_view(), name='company_edit'),

    # Branches
    path('branches/', views.BranchListView.as_view(), name='branch_list'),
    path('branches/create/', views.BranchCreateView.as_view(), name='branch_create'),
    path('branches/<int:pk>/edit/', views.BranchUpdateView.as_view(), name='branch_edit'),

    # Departments
    path('departments/', views.DepartmentListView.as_view(), name='department_list'),
    path('departments/create/', views.DepartmentCreateView.as_view(), name='department_create'),
    path('departments/<int:pk>/edit/', views.DepartmentUpdateView.as_view(), name='department_edit'),

    # Job Positions
    path('positions/', views.JobPositionListView.as_view(), name='position_list'),
    path('positions/create/', views.JobPositionCreateView.as_view(), name='position_create'),
    path('positions/<int:pk>/edit/', views.JobPositionUpdateView.as_view(), name='position_edit'),

    # Fiscal Years
    path('fiscal-years/', views.FiscalYearListView.as_view(), name='fiscal_year_list'),

    # Taxes
    path('taxes/', views.TaxConfigurationListView.as_view(), name='tax_list'),
    path('taxes/create/', views.TaxConfigurationCreateView.as_view(), name='tax_create'),
    path('taxes/<int:pk>/edit/', views.TaxConfigurationUpdateView.as_view(), name='tax_edit'),

    # Currencies
    path('currencies/', views.CurrencyListView.as_view(), name='currency_list'),
    path('currencies/create/', views.CurrencyCreateView.as_view(), name='currency_create'),
    path('currencies/<int:pk>/edit/', views.CurrencyUpdateView.as_view(), name='currency_edit'),
]
