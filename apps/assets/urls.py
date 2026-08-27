from django.urls import path
from . import views

app_name = 'assets'

urlpatterns = [
    path('', views.AssetListView.as_view(), name='asset_list'),
    path('create/', views.AssetCreateView.as_view(), name='asset_create'),
    path('<int:pk>/', views.AssetDetailView.as_view(), name='asset_detail'),
    path('<int:pk>/edit/', views.AssetUpdateView.as_view(), name='asset_edit'),
    path('<int:pk>/assign/', views.AssignAssetView.as_view(), name='asset_assign'),
    path('<int:pk>/return/', views.ReturnAssetView.as_view(), name='asset_return'),
    path('<int:pk>/add-maintenance/', views.AddMaintenanceLogView.as_view(), name='add_maintenance'),
]
