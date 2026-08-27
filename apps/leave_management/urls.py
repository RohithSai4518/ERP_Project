from django.urls import path
from . import views

app_name = 'leave_management'

urlpatterns = [
    path('', views.LeaveRequestListView.as_view(), name='leave_list'),
    path('my-leaves/', views.MyLeaveView.as_view(), name='my_leaves'),
    path('<int:pk>/approve/', views.ApproveLeaveView.as_view(), name='leave_approve'),
    path('<int:pk>/reject/', views.RejectLeaveView.as_view(), name='leave_reject'),

    # Leave Types
    path('types/', views.LeaveTypeListView.as_view(), name='type_list'),
    path('types/create/', views.LeaveTypeCreateView.as_view(), name='type_create'),
    path('types/<int:pk>/edit/', views.LeaveTypeUpdateView.as_view(), name='type_edit'),

    # Holidays
    path('holidays/', views.HolidayListView.as_view(), name='holiday_list'),
]
