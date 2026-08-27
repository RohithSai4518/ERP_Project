from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    path('', views.AttendanceListView.as_view(), name='attendance_list'),
    path('my-attendance/', views.MyAttendanceView.as_view(), name='my_attendance'),
    path('check-in/', views.AttendanceCheckInView.as_view(), name='check_in'),
    path('check-out/', views.AttendanceCheckOutView.as_view(), name='check_out'),
    
    # Shifts
    path('shifts/', views.ShiftListView.as_view(), name='shift_list'),
    path('shifts/create/', views.ShiftCreateView.as_view(), name='shift_create'),
    path('shifts/<int:pk>/edit/', views.ShiftUpdateView.as_view(), name='shift_edit'),
]
