from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    # Stock Matrix
    path('', views.StockLevelListView.as_view(), name='stock_list'),
    
    # Warehouses
    path('warehouses/', views.WarehouseListView.as_view(), name='warehouse_list'),
    path('warehouses/create/', views.WarehouseCreateView.as_view(), name='warehouse_create'),
    path('warehouses/<int:pk>/', views.WarehouseDetailView.as_view(), name='warehouse_detail'),

    # Movements Ledger
    path('movements/', views.StockMovementListView.as_view(), name='movement_list'),

    # Transfers
    path('transfers/', views.StockTransferListView.as_view(), name='transfer_list'),
    path('transfers/create/', views.StockTransferCreateView.as_view(), name='transfer_create'),
    path('transfers/<int:pk>/', views.StockTransferDetailView.as_view(), name='transfer_detail'),
    path('transfers/<int:pk>/execute/', views.ExecuteTransferView.as_view(), name='transfer_execute'),

    # Adjustments
    path('adjustments/', views.StockAdjustmentListView.as_view(), name='adjustment_list'),
    path('adjustments/<int:pk>/', views.StockAdjustmentDetailView.as_view(), name='adjustment_detail'),
]
