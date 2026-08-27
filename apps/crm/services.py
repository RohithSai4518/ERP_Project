from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from .models import (
    Customer, CustomerContact, CustomerAddress, CustomerCategory,
    Lead, LeadStatus, Opportunity, PipelineStage, ActivityLog
)

class CRMService:
    """
    Business logic for customer account creation, lead conversion, pipeline stages, and kanban statistics.
    """

    @classmethod
    @transaction.atomic
    def create_customer(cls, data: dict, contact_data: dict = None, address_data: dict = None) -> Customer:
        """
        Creates customer record with automatically generated sequential customer code.
        """
        if not data.get('customer_code'):
            data['customer_code'] = NumberingSequenceService.generate_next_code('customer', custom_prefix='CUST-')

        if not data.get('company'):
            data['company'] = OrganizationService.get_default_company()

        if not data.get('currency'):
            data['currency'] = data['company'].currency

        customer = Customer.objects.create(**data)

        if contact_data and (contact_data.get('first_name') or contact_data.get('email')):
            CustomerContact.objects.create(
                customer=customer,
                first_name=contact_data.get('first_name', 'Primary'),
                last_name=contact_data.get('last_name', 'Contact'),
                email=contact_data.get('email', customer.email),
                phone=contact_data.get('phone', customer.phone),
                job_title=contact_data.get('job_title', 'Business Representative'),
                is_primary=True
            )

        if address_data and address_data.get('address_line_1'):
            CustomerAddress.objects.create(
                customer=customer,
                address_line_1=address_data.get('address_line_1'),
                city=address_data.get('city', 'Main City'),
                state=address_data.get('state', ''),
                postal_code=address_data.get('postal_code', ''),
                country=address_data.get('country', 'United States'),
                is_default=True
            )

        return customer

    @classmethod
    @transaction.atomic
    def convert_lead(cls, lead: Lead, deal_title: str = None, deal_amount: Decimal = None, user=None) -> tuple[Customer, Opportunity]:
        """
        Converts a qualified lead into a permanent Customer account and a Sales Opportunity in the pipeline.
        """
        # Create Customer from Lead
        customer_name = lead.company_name or lead.contact_name
        company = OrganizationService.get_default_company()

        customer = Customer.objects.create(
            company=company,
            customer_code=NumberingSequenceService.generate_next_code('customer', custom_prefix='CUST-'),
            name=customer_name,
            email=lead.email,
            phone=lead.phone,
            currency=company.currency,
            assigned_sales_rep=lead.assigned_to or user
        )

        # Create Primary Contact
        name_parts = lead.contact_name.split()
        first_name = name_parts[0] if name_parts else 'Primary'
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else 'Contact'
        CustomerContact.objects.create(
            customer=customer,
            first_name=first_name,
            last_name=last_name,
            email=lead.email,
            phone=lead.phone,
            is_primary=True
        )

        # Get initial pipeline stage (e.g. Discovery / Qualification)
        initial_stage = PipelineStage.objects.filter(is_active=True).order_by('order_sequence').first()
        if not initial_stage:
            initial_stage = PipelineStage.objects.create(
                code='DISCOVERY',
                name='Discovery & Qualification',
                order_sequence=1,
                win_probability_percent=20
            )

        # Create Opportunity
        opp_code = NumberingSequenceService.generate_next_code('opportunity', custom_prefix='OPP-')
        opportunity = Opportunity.objects.create(
            opportunity_code=opp_code,
            title=deal_title or lead.title or f"Deal with {customer.name}",
            customer=customer,
            lead=lead,
            stage=initial_stage,
            deal_amount=deal_amount or lead.estimated_value,
            assigned_to=lead.assigned_to or user
        )

        # Update Lead status
        lead.status = LeadStatus.CONVERTED
        lead.converted_to_customer = customer
        lead.converted_at = timezone.now()
        lead.save(update_fields=['status', 'converted_to_customer', 'converted_at', 'updated_at'])

        # Transfer activities to customer and opportunity
        lead.activities.update(customer=customer, opportunity=opportunity)

        return customer, opportunity

    @classmethod
    def get_pipeline_kanban_data(cls) -> list[dict]:
        """
        Returns structured data per pipeline stage with total deal values and opportunities for Kanban view.
        """
        stages = PipelineStage.objects.filter(is_active=True).order_by('order_sequence')
        kanban = []

        for stage in stages:
            opps = stage.opportunities.select_related('customer', 'assigned_to').all()
            total_value = sum((o.deal_amount for o in opps), Decimal('0.00'))
            kanban.append({
                'stage': stage,
                'opportunities': opps,
                'count': opps.count(),
                'total_value': total_value
            })

        return kanban
