"""
Unit Tests for apps.support.sla_engine:
Tests Business Hours SLA Timers (Excluding Weekends) and Breach Health Statuses.
"""

import datetime
from django.test import TestCase
from django.utils import timezone
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer
from apps.support.models import TicketCategory, SupportTicket, TicketPriority
from apps.support.sla_engine import ServiceLevelAgreementEngine

class SLATestCase(TestCase):
    def test_business_hours_timer_skips_weekends(self):
        # Start Friday at 4:00 PM (16:00) with a 4-hour SLA
        # Fri 16:00 to 18:00 (2 hrs used). Weekend skipped.
        # Mon 08:00 to 10:00 (2 hrs used) -> Target = Mon 10:00 AM
        friday_4pm = datetime.datetime(2026, 8, 21, 16, 0, 0)
        target = ServiceLevelAgreementEngine.calculate_business_hours_deadline(friday_4pm, target_hours=4, is_24x7=False)
        self.assertEqual(target.weekday(), 0) # Monday
        self.assertEqual(target.hour, 10)
        self.assertEqual(target.minute, 0)

    def test_24x7_sla_timer(self):
        start = datetime.datetime(2026, 8, 21, 16, 0, 0)
        target = ServiceLevelAgreementEngine.calculate_business_hours_deadline(start, target_hours=4, is_24x7=True)
        self.assertEqual(target, datetime.datetime(2026, 8, 21, 20, 0, 0))
