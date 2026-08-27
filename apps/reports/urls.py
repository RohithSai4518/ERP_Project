from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.ReportsIndexView.as_view(), name='index'),
    path('ar-aging/', views.ARAgingReportView.as_view(), name='ar_aging'),
    path('inventory-valuation/', views.InventoryValuationReportView.as_view(), name='inventory_valuation'),
    path('executive-analytics/', views.ExecutiveAnalyticsView.as_view(), name='executive_analytics'),
    path('api/executive-analytics/', views.ExecutiveAnalyticsApiView.as_view(), name='executive_analytics_api'),
]
