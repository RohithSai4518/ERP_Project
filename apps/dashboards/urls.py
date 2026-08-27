from django.urls import path
from . import views

app_name = 'dashboards'

urlpatterns = [
    path('', views.MainDashboardView.as_view(), name='main_dashboard'),
    path('api/charts/', views.DashboardChartsApiView.as_view(), name='api_charts'),
]
