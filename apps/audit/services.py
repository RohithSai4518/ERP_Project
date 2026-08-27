from decimal import Decimal
from datetime import datetime, date
from django.utils import timezone
from .models import AuditLog, AuditAction
from .middleware import get_current_user, get_current_ip, get_current_request

class AuditService:
    """
    Central service for logging operations, approvals, security events, and database diffs.
    """

    log_action = log

    @classmethod
    def log(cls, action: str, module: str, instance=None, user=None, changes: dict = None, description: str = '', ip_address: str = None) -> AuditLog:
        """
        Creates a structured audit log entry. Automatically discovers actor and IP if not explicitly provided.
        """
        req = get_current_request()
        actor = user or get_current_user()
        ip = ip_address or get_current_ip()
        user_agent = req.META.get('HTTP_USER_AGENT', '')[:500] if req else ''

        actor_name = 'System'
        if actor:
            actor_name = actor.get_full_name() or actor.username

        model_name = ''
        object_id = ''
        object_repr = ''

        if instance is not None:
            model_name = instance.__class__.__name__
            object_id = str(getattr(instance, 'pk', ''))
            object_repr = str(instance)[:250]

        # Sanitize changes dictionary
        clean_changes = cls._sanitize_changes(changes or {})

        log_entry = AuditLog.objects.create(
            user=actor if (actor and getattr(actor, 'pk', None)) else None,
            actor_name=actor_name,
            action=action,
            module=module,
            model_name=model_name,
            object_id=object_id,
            object_repr=object_repr,
            ip_address=ip,
            user_agent=user_agent,
            changes=clean_changes,
            description=description,
            timestamp=timezone.now()
        )
        return log_entry

    @classmethod
    def _sanitize_changes(cls, changes: dict) -> dict:
        """Ensures all values inside changes dictionary are JSON-serializable."""
        clean = {}
        for key, val in changes.items():
            if isinstance(val, dict):
                clean[key] = {
                    'old': cls._serialize_val(val.get('old')),
                    'new': cls._serialize_val(val.get('new'))
                }
            else:
                clean[key] = cls._serialize_val(val)
        return clean

    @classmethod
    def _serialize_val(cls, val):
        if isinstance(val, (datetime, date)):
            return val.isoformat()
        if isinstance(val, Decimal):
            return str(val)
        if hasattr(val, 'pk'):
            return f"{val.__class__.__name__}({val.pk})"
        return val

    @classmethod
    def compute_diff(cls, old_dict: dict, new_dict: dict, ignore_fields: set = None) -> dict:
        """Computes field changes between old and new state dictionaries."""
        ignored = ignore_fields or {'updated_at', 'created_at', 'last_activity', 'password'}
        diff = {}
        all_keys = set(old_dict.keys()) | set(new_dict.keys())

        for key in all_keys:
            if key in ignored:
                continue
            old_val = old_dict.get(key)
            new_val = new_dict.get(key)
            if old_val != new_val:
                diff[key] = {'old': old_val, 'new': new_val}

        return diff
