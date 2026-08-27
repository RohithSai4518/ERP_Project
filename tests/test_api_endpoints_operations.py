"""
API Integration Tests: Operations, Projects & Support Endpoints
Tests REST API endpoints for Projects, Tasks, and Support Tickets.
"""

from decimal import Decimal
from django.test import TestCase
from django.test.client import Client
from apps.accounts.models import User
from apps.organization.models import Currency
from apps.projects.models import ProjectCategory, Project, Task, TaskStatus
from apps.crm.models import CustomerCategory, Customer
from apps.support.models import TicketCategory, SupportTicket, TicketPriority, TicketStatus

class APIOperationsEndpointsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="api_ops_user", email="ops_api@nexus.internal")
        self.client.force_login(self.user)

        self.pcat = ProjectCategory.objects.create(name="Software Engineering")
        self.project = Project.objects.create(
            project_code="PRJ-API-01", name="ERP Mobile App", category=self.pcat,
            project_manager=self.user, budget=Decimal('75000.00'), status="in_progress"
        )
        self.task = Task.objects.create(
            project=self.project, task_code="TSK-API-01", title="Auth Screens",
            assigned_to=self.user, status=TaskStatus.IN_PROGRESS
        )

        self.usd = Currency.objects.create(code="USD", name="US Dollar", symbol="$", exchange_rate_to_base=Decimal('1.000000'), is_base=True)
        self.ccat = CustomerCategory.objects.create(name="Enterprise", code="ENT")
        self.customer = Customer.objects.create(customer_code="CUST-OPS-01", name="Stark Industries", category=self.ccat, currency=self.usd)
        self.tcat = TicketCategory.objects.create(name="Software Bug", code="TCAT-BUG")

        self.ticket = SupportTicket.objects.create(
            ticket_number="TCK-API-01", customer=self.customer, category=self.tcat,
            subject="Login Timeout", priority=TicketPriority.MEDIUM, status=TicketStatus.OPEN
        )

    def test_get_projects_api(self):
        resp = self.client.get('/api/v1/projects/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['project_code'], "PRJ-API-01")

    def test_get_support_tickets_api(self):
        resp = self.client.get('/api/v1/tickets/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data[0]['ticket_number'], "TCK-API-01")
