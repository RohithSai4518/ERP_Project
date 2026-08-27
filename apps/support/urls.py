from django.urls import path
from . import views

app_name = 'support'

urlpatterns = [
    path('', views.SupportTicketListView.as_view(), name='ticket_list'),
    path('create/', views.SupportTicketCreateView.as_view(), name='ticket_create'),
    path('<int:pk>/', views.SupportTicketDetailView.as_view(), name='ticket_detail'),
    path('<int:pk>/add-comment/', views.AddTicketCommentView.as_view(), name='add_comment'),
    path('<int:pk>/resolve/', views.ResolveTicketView.as_view(), name='resolve_ticket'),
]
