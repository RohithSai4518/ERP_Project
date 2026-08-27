from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin
from .models import UserSession

class UserSessionActivityMiddleware(MiddlewareMixin):
    """
    Tracks and updates the last active timestamp for authenticated users and active browser sessions.
    """
    def process_request(self, request):
        if request.user.is_authenticated:
            now = timezone.now()
            # Update user model if more than 5 minutes since last activity
            if not request.user.last_activity or (now - request.user.last_activity).total_seconds() > 300:
                request.user.last_activity = now
                request.user.save(update_fields=['last_activity'])

            # Update active session
            if request.session.session_key:
                UserSession.objects.filter(session_key=request.session.session_key).update(last_activity=now)
