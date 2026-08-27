from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    # Quotations
    path('quotations/', views.QuotationListView.as_view(), name='quotation_list'),
    path('quotations/create/', views.QuotationCreateView.as_view(), name='quotation_create'),
    path('quotations/<int:pk>/', views.QuotationDetailView.as_view(), name='quotation_detail'),
    path('quotations/<int:pk>/convert/', views.ConvertQuotationToOrderView.as_view(), name='quotation_convert'),

    # Sales Orders
    path('orders/', views.SalesOrderListView.as_view(), name='so_list'),
    path('orders/create/', views.SalesOrderCreateView.as_view(), name='so_create'),
    path('orders/<int:pk>/', views.SalesOrderDetailView.as_view(), name='so_detail'),
    path('orders/<int:pk>/fulfill/', views.FulfillSalesOrderView.as_view(), name='so_fulfill'),
    path('orders/<int:pk>/create-invoice/', views.InvoiceSalesOrderView.as_view(), name='so_create_invoice'),

    # Invoices
    path('invoices/', views.CustomerInvoiceListView.as_view(), name='invoice_list'),
    path('invoices/<int:pk>/', views.CustomerInvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoices/<int:pk>/record-payment/', views.RecordInvoicePaymentView.as_view(), name='record_payment'),
]
