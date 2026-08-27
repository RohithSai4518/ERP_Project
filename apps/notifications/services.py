from django.db import transaction
from django.utils import timezone
from .models import Notification, NotificationCategory, NotificationPreference

class NotificationService:
    """
    Central event dispatcher creating structured user notifications.
    """

    @classmethod
    @transaction.atomic
    def send_notification(cls, recipient, title: str, message: str, category: str = NotificationCategory.INFO, link_url: str = '', sender=None) -> Notification:
        """
        Dispatches a notification to recipient user adhering to their notification preferences.
        """
        if not recipient or not recipient.is_active:
            return None

        # Check preferences if exists
        pref = getattr(recipient, 'notification_preferences', None)
        if pref and not pref.in_app_alerts:
            return None

        notification = Notification.objects.create(
            recipient=recipient,
            sender=sender,
            title=title,
            message=message,
            category=category,
            link_url=link_url,
            is_read=False
        )
        return notification

    @classmethod
    def mark_as_read(cls, notification_id: int, user) -> bool:
        """Marks a single notification as read."""
        notif = Notification.objects.filter(id=notification_id, recipient=user).first()
        if notif:
            notif.mark_read()
            return True
        return False

    @classmethod
    def mark_all_as_read(cls, user) -> int:
        """Marks all unread notifications for a user as read."""
        return Notification.objects.filter(recipient=user, is_read=False).update(
            is_read=True,
            read_at=timezone.now()
        )

    @classmethod
    def get_unread_count(cls, user) -> int:
        """Returns total unread notifications count."""
        if not user.is_authenticated:
            return 0
        return Notification.objects.filter(recipient=user, is_read=False).count()

    @classmethod
    def send(cls, user=None, title="", message="", category=NotificationCategory.INFO, link_url="", recipient=None, **kwargs):
        target_user = user or recipient
        return cls.send_notification(target_user, title, message, category, link_url, **kwargs)

    @classmethod
    def mark_all_read_for_user(cls, user) -> int:
        return cls.mark_all_as_read(user)

# Backward compatibility alias for tests
NotificationDispatcher = NotificationService

