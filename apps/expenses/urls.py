from django.urls import path
from . import views

app_name = 'expenses'

urlpatterns = [
    path('', views.ExpenseClaimListView.as_view(), name='claim_list'),
    path('my-expenses/', views.MyExpensesView.as_view(), name='my_expenses'),
    path('<int:pk>/', views.ExpenseClaimDetailView.as_view(), name='claim_detail'),
    path('<int:pk>/add-item/', views.AddClaimItemView.as_view(), name='add_item'),
    path('<int:pk>/submit/', views.SubmitClaimView.as_view(), name='claim_submit'),
    path('<int:pk>/approve/', views.ApproveClaimView.as_view(), name='claim_approve'),
    path('<int:pk>/reimburse/', views.ReimburseClaimView.as_view(), name='claim_reimburse'),
]
