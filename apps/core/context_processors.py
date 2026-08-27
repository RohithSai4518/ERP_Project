from django.conf import settings
from django.utils import timezone

def erp_context(request):
    """
    Global template context processor injecting standard ERP layout variables,
    company configuration, user role profile, and notification counts.
    """
    context = {
        'ERP_COMPANY_NAME': getattr(settings, 'COMPANY_NAME', 'Nexus Enterprise Corp'),
        'ERP_DEFAULT_CURRENCY': getattr(settings, 'DEFAULT_CURRENCY', 'USD'),
        'ERP_CURRENCY_SYMBOL': '$',
        'CURRENT_YEAR': timezone.now().year,
        'NOW': timezone.now(),
        'unread_notifications_count': 0,
        'user_role_name': 'Guest',
        'user_roles': [],
        'is_super_admin': False,
    }

    if request.user.is_authenticated:
        # Check superadmin status
        context['is_super_admin'] = request.user.is_superuser
        
        # Attach user role information
        if hasattr(request.user, 'role') and request.user.role:
            context['user_role_name'] = request.user.role.name
            context['user_role_code'] = request.user.role.code
        elif request.user.is_superuser:
            context['user_role_name'] = 'Super Administrator'
            context['user_role_code'] = 'super_admin'

        # Fetch unread notifications count if notifications app is available
        try:
            from apps.notifications.models import Notification
            context['unread_notifications_count'] = Notification.objects.filter(
                recipient=request.user,
                is_read=False
            ).count()
        except Exception:
            context['unread_notifications_count'] = 0

    return context
