"""
Unit Tests for apps.notifications:
In-app Notification Dispatcher, Unread Tracking, and Bulk Mark As Read.
"""

from django.test import TestCase
from apps.accounts.models import User
from apps.notifications.models import Notification, NotificationCategory
from apps.notifications.services import NotificationDispatcher

class NotificationsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="notify_user", email="notify@nexus.internal")

    def test_notification_dispatch_and_read_state(self):
        n = NotificationDispatcher.send(
            user=self.user,
            title="Purchase Order Approved",
            message="PO-2026-0099 has been approved by management.",
            category=NotificationCategory.SUCCESS,
            link_url="/procurement/po/1/"
        )

        self.assertFalse(n.is_read)
        self.assertEqual(NotificationDispatcher.get_unread_count(self.user), 1)

        NotificationDispatcher.mark_as_read(n.pk, self.user)
        self.assertEqual(NotificationDispatcher.get_unread_count(self.user), 0)

    def test_mark_all_read(self):
        NotificationDispatcher.send(self.user, "Alert 1", "Message 1", NotificationCategory.INFO)
        NotificationDispatcher.send(self.user, "Alert 2", "Message 2", NotificationCategory.WARNING)
        self.assertEqual(NotificationDispatcher.get_unread_count(self.user), 2)

        NotificationDispatcher.mark_all_read_for_user(self.user)
        self.assertEqual(NotificationDispatcher.get_unread_count(self.user), 0)
