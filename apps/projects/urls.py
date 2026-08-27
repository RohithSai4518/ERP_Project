from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.ProjectListView.as_view(), name='project_list'),
    path('create/', views.ProjectCreateView.as_view(), name='project_create'),
    path('<int:pk>/', views.ProjectDetailView.as_view(), name='project_detail'),
    path('<int:pk>/edit/', views.ProjectUpdateView.as_view(), name='project_edit'),
    path('<int:pk>/add-task/', views.AddTaskView.as_view(), name='add_task'),
    path('<int:pk>/log-timesheet/', views.LogTimesheetView.as_view(), name='log_timesheet'),
    path('<int:pk>/tasks/<int:task_id>/status/', views.UpdateTaskStatusView.as_view(), name='update_task_status'),
]
