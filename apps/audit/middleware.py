import threading
from django.utils.deprecation import MiddlewareMixin

_thread_locals = threading.local()

def get_current_request():
    """Returns the current HTTP request stored in thread-local storage."""
    return getattr(_thread_locals, 'request', None)

def get_current_user():
    """Returns the current authenticated user from thread-local request."""
    req = get_current_request()
    if req and hasattr(req, 'user') and req.user.is_authenticated:
        return req.user
    return None

def get_current_ip():
    """Returns the client IP address from current request."""
    req = get_current_request()
    if req:
        x_forwarded = req.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            return x_forwarded.split(',')[0].strip()
        return req.META.get('REMOTE_ADDR', '127.0.0.1')
    return '127.0.0.1'

class AuditTrailMiddleware(MiddlewareMixin):
    """
    Middleware that captures the current HTTP request into thread-local storage
    for universal audit logging across services and models.
    """
    def process_request(self, request):
        _thread_locals.request = request

    def process_response(self, request, response):
        if hasattr(_thread_locals, 'request'):
            del _thread_locals.request
        return response

    def process_exception(self, request, exception):
        if hasattr(_thread_locals, 'request'):
            del _thread_locals.request
