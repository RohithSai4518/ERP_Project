from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.contrib import messages
from .models import Notification
from .services import NotificationService

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'notifications/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 30

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user).order_by('-created_at')

class MarkNotificationReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        NotificationService.mark_as_read(pk, request.user)
        next_url = request.POST.get('next') or request.GET.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('notifications:notification_list')

class MarkAllNotificationsReadView(LoginRequiredMixin, View):
    def post(self, request):
        count = NotificationService.mark_all_as_read(request.user)
        messages.success(request, f"Marked {count} notifications as read.")
        return redirect('notifications:notification_list')

class UnreadNotificationsApiView(LoginRequiredMixin, View):
    """API endpoint for dynamic header polling / drawer rendering."""
    def get(self, request):
        unread_qs = Notification.objects.filter(recipient=request.user, is_read=False).order_by('-created_at')[:10]
        data = {
            'count': NotificationService.get_unread_count(request.user),
            'notifications': [
                {
                    'id': n.id,
                    'title': n.title,
                    'message': n.message,
                    'category': n.category,
                    'link_url': n.link_url,
                    'time_ago': n.created_at.strftime('%b %d, %H:%M')
                } for n in unread_qs
            ]
        }
        return JsonResponse(data)
