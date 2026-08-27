"""
Unit Tests for apps.support:
Support Tickets, SLA Deadline calculation, Threaded Discussion Comments, and Resolutions.
"""

import datetime
from django.test import TestCase
from django.utils import timezone
from apps.accounts.models import User
from apps.organization.models import Currency
from apps.crm.models import CustomerCategory, Customer
from apps.support.models import TicketCategory, SupportTicket, TicketComment, TicketPriority, TicketStatus
from apps.support.services import SupportService

class SupportTestCase(TestCase):
    def setUp(self):
        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=1.0, is_base=True)
        self.cust_cat = CustomerCategory.objects.create(name="Enterprise", code="CAT-ENT")
        self.customer = Customer.objects.create(
            customer_code="CUST-SUP-01",
            name="Orion Technologies",
            category=self.cust_cat,
            currency=self.usd,
            is_active=True
        )

        self.category = TicketCategory.objects.create(
            name="Critical Infrastructure",
            code="TC-CRIT",
            sla_hours_resolution=4
        )

    def test_sla_deadline_auto_calculation(self):
        ticket = SupportService.create_ticket(
            customer=self.customer,
            category=self.category,
            priority=TicketPriority.CRITICAL,
            subject="Storage Array Controller Unreachable",
            description="SAN node controller B is failing ping checks.",
            contact_name="Michael Scott",
            contact_email="m.scott@orion.internal"
        )
        self.assertIsNotNone(ticket.sla_due_at)
        self.assertEqual(ticket.priority, TicketPriority.CRITICAL)
        self.assertEqual(ticket.status, TicketStatus.NEW)

    def test_ticket_comments_and_resolution(self):
        ticket = SupportService.create_ticket(
            customer=self.customer,
            category=self.category,
            priority=TicketPriority.MEDIUM,
            subject="License Key Renewal",
            description="Please issue annual license key.",
            contact_name="Dwight Schrute",
            contact_email="d.schrute@orion.internal"
        )

        # Add comment
        comment = SupportService.add_comment(
            ticket=ticket,
            author_name="Support Agent Pam",
            message="License key has been regenerated.",
            is_internal_note=False
        )
        self.assertEqual(ticket.comments.count(), 1)

        # Resolve ticket
        SupportService.resolve_ticket(ticket, resolution_notes="New license key transmitted to customer contact.")
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.RESOLVED)
        self.assertIsNotNone(ticket.resolved_at)
