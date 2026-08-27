"""
Nexus ERP Package Initialization
"""
# Celery integration import (optional for local/test runs)
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:
    pass
