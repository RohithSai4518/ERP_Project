"""
Unit Tests for Support Helpdesk SLA Breach Escalations:
Validates SLA priority timers, automated health status transitions,
and business-hours calculations across multi-day weekend spans.
"""

import datetime
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from apps.accounts.models import User
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer
from apps.support.models import TicketCategory, SupportTicket, TicketPriority, TicketStatus
from apps.support.sla_engine import ServiceLevelAgreementEngine

class SupportHelpdeskSLAEscalationsTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.cat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.cust = Customer.objects.create(customer_code="CUST-SLA-01", name="Alpha Telecom", category=self.cat, currency=self.usd)
        self.tcat = TicketCategory.objects.create(name="Hardware Fault", code="TCAT-HW")
        self.agent = User.objects.create_user(username="agent_sla", email="agent@nexus.internal")

    def test_sla_breach_detection_on_expired_ticket(self):
        # Create ticket with SLA due 2 hours in the past
        past_due = timezone.now() - datetime.timedelta(hours=2)
        ticket = SupportTicket.objects.create(
            ticket_number="TCK-BREACH-01", customer=self.cust, category=self.tcat,
            subject="Server Down", priority=TicketPriority.URGENT, status=TicketStatus.OPEN,
            sla_due_at=past_due
        )

        health = ServiceLevelAgreementEngine.check_sla_health(ticket)
        self.assertTrue(health['is_breached'])
        self.assertEqual(health['sla_health_status'], 'BREACHED')
        self.assertLess(health['time_left_minutes'], 0)
