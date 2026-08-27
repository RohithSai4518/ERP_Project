"""
Nexus ERP URL Configuration
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Public home page; the authenticated dashboard remains at /dashboards/
    path('', TemplateView.as_view(template_name='home.html'), name='root_index'),
    
    # Authentication & Access Control
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),
    
    # Organization Management
    path('organization/', include('apps.organization.urls', namespace='organization')),
    
    # Human Resources & Workforce
    path('employees/', include('apps.employees.urls', namespace='employees')),
    path('attendance/', include('apps.attendance.urls', namespace='attendance')),
    path('leave/', include('apps.leave_management.urls', namespace='leave_management')),
    path('payroll/', include('apps.payroll.urls', namespace='payroll')),
    
    # CRM & Customer Relationships
    path('crm/', include('apps.crm.urls', namespace='crm')),
    
    # Products & Catalog
    path('products/', include('apps.products.urls', namespace='products')),
    
    # Inventory & Warehouses
    path('inventory/', include('apps.inventory.urls', namespace='inventory')),
    
    # Procurement & Purchasing
    path('procurement/', include('apps.procurement.urls', namespace='procurement')),
    
    # Sales & Order-to-Cash
    path('sales/', include('apps.sales.urls', namespace='sales')),
    
    # Finance & Double-Entry Accounting
    path('accounting/', include('apps.accounting.urls', namespace='accounting')),
    
    # Project & Task Management
    path('projects/', include('apps.projects.urls', namespace='projects')),
    
    # Company Assets
    path('assets/', include('apps.assets.urls', namespace='assets')),
    
    # Expense Tracking & Claims
    path('expenses/', include('apps.expenses.urls', namespace='expenses')),
    
    # Support & Helpdesk
    path('support/', include('apps.support.urls', namespace='support')),
    
    # Notifications & Alerts
    path('notifications/', include('apps.notifications.urls', namespace='notifications')),
    
    # Analytics & Dashboards
    path('dashboards/', include('apps.dashboards.urls', namespace='dashboards')),
    
    # Custom Reports & Exports
    path('reports/', include('apps.reports.urls', namespace='reports')),
    
    # Audit Trail & System Logs
    path('audit/', include('apps.audit.urls', namespace='audit')),
    
    # REST API Endpoints (v1)
    # path('api/v1/', include('apps.api.urls', namespace='api')),  # Temporarily disabled for setup
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
