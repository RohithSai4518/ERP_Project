from django.urls import path
from . import views

app_name = 'crm'

urlpatterns = [
    # Customers
    path('customers/', views.CustomerListView.as_view(), name='customer_list'),
    path('customers/create/', views.CustomerCreateView.as_view(), name='customer_create'),
    path('customers/<int:pk>/', views.CustomerDetailView.as_view(), name='customer_detail'),
    path('customers/<int:pk>/edit/', views.CustomerUpdateView.as_view(), name='customer_edit'),
    path('customers/<int:pk>/add-contact/', views.AddCustomerContactView.as_view(), name='add_contact'),
    path('customers/<int:pk>/add-address/', views.AddCustomerAddressView.as_view(), name='add_address'),

    # Leads
    path('leads/', views.LeadListView.as_view(), name='lead_list'),
    path('leads/create/', views.LeadCreateView.as_view(), name='lead_create'),
    path('leads/<int:pk>/convert/', views.LeadConvertView.as_view(), name='lead_convert'),

    # Pipeline & Opportunities
    path('pipeline/', views.OpportunityKanbanView.as_view(), name='opportunity_kanban'),
    path('opportunities/create/', views.OpportunityCreateView.as_view(), name='opportunity_create'),
]
