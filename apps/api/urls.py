from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'api'

router = DefaultRouter()
router.register('users', views.UserViewSet)
router.register('companies', views.CompanyViewSet)
router.register('branches', views.BranchViewSet)
router.register('departments', views.DepartmentViewSet)
router.register('employees', views.EmployeeViewSet)
router.register('customers', views.CustomerViewSet)
router.register('leads', views.LeadViewSet)
router.register('opportunities', views.OpportunityViewSet)
router.register('products', views.ProductViewSet)
router.register('warehouses', views.WarehouseViewSet)
router.register('stock-levels', views.StockLevelViewSet)
router.register('suppliers', views.SupplierViewSet)
router.register('purchase-orders', views.PurchaseOrderViewSet)
router.register('sales-orders', views.SalesOrderViewSet)
router.register('invoices', views.CustomerInvoiceViewSet)
router.register('accounts', views.AccountViewSet)
router.register('journal-entries', views.JournalEntryViewSet)
router.register('projects', views.ProjectViewSet)
router.register('tasks', views.TaskViewSet)
router.register('assets', views.AssetViewSet)
router.register('expenses', views.ExpenseClaimViewSet)
router.register('support-tickets', views.SupportTicketViewSet)

urlpatterns = [
    path('v1/', include(router.urls)),
]
