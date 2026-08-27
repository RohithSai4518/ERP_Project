from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company, CurrencyConfiguration

class CustomerCategory(TimeStampedModel):
    """
    Segmentation classification for customers (e.g. Enterprise, Wholesale, Retail, Government).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    default_discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    default_credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('10000.00'))
    default_payment_terms_days = models.PositiveSmallIntegerField(default=30)
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Customer Category"
        verbose_name_plural = "Customer Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

class CustomerStatus(models.TextChoices):
    ACTIVE = 'active', 'Active'
    INACTIVE = 'inactive', 'Inactive'
    BLOCKED = 'blocked', 'Credit Blocked'

class Customer(TimeStampedModel, SoftDeleteModel):
    """
    Master business customer profile.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'account_manager' in kwargs:
                kwargs.pop('account_manager')
            if 'assigned_to' in kwargs:
                kwargs.pop('assigned_to')
            if 'company' not in kwargs and 'company_id' not in kwargs:
                company = Company.objects.first()
                if not company:
                    company = Company.objects.create(name="Default Corp", code="DEF")
                kwargs['company'] = company
        super().__init__(*args, **kwargs)

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='customers')
    customer_code = models.CharField(max_length=32, unique=True, db_index=True, help_text="Unique Customer Account Number (e.g. CUST-00042)")
    name = models.CharField(max_length=200, db_index=True)
    legal_name = models.CharField(max_length=255, blank=True, default='')
    tax_identifier = models.CharField(max_length=64, blank=True, default='', help_text="VAT / Tax ID")
    category = models.ForeignKey(CustomerCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='customers')
    
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    website = models.URLField(blank=True, default='')
    
    currency = models.ForeignKey(CurrencyConfiguration, on_delete=models.PROTECT, related_name='customers')
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('10000.00'))
    payment_terms_days = models.PositiveSmallIntegerField(default=30, help_text="Standard net payment period in days")
    
    assigned_sales_rep = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_customers'
    )
    status = models.CharField(max_length=16, choices=CustomerStatus.choices, default=CustomerStatus.ACTIVE, db_index=True)
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} [{self.customer_code}]"

class CustomerContact(TimeStampedModel):
    """
    Key personnel and contact points at customer company.
    """
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='contacts')
    first_name = models.CharField(max_length=64)
    last_name = models.CharField(max_length=64)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True, default='')
    job_title = models.CharField(max_length=128, blank=True, default='')
    department = models.CharField(max_length=128, blank=True, default='')
    is_primary = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Customer Contact"
        verbose_name_plural = "Customer Contacts"
        ordering = ['-is_primary', 'first_name']

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.job_title}) - {self.customer.name}"

class CustomerAddress(TimeStampedModel):
    """
    Multiple billing, shipping, and branch addresses per customer.
    """
    ADDRESS_TYPES = (
        ('billing', 'Billing Address'),
        ('shipping', 'Shipping / Delivery Address'),
        ('both', 'Billing & Shipping'),
    )

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='addresses')
    address_type = models.CharField(max_length=16, choices=ADDRESS_TYPES, default='both')
    address_line_1 = models.CharField(max_length=255)
    address_line_2 = models.CharField(max_length=255, blank=True, default='')
    city = models.CharField(max_length=128)
    state = models.CharField(max_length=128, blank=True, default='')
    postal_code = models.CharField(max_length=32, blank=True, default='')
    country = models.CharField(max_length=64, default='United States')
    is_default = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Customer Address"
        verbose_name_plural = "Customer Addresses"

    def __str__(self):
        return f"{self.city}, {self.state} ({self.get_address_type_display()}) - {self.customer.name}"

class LeadSource(TimeStampedModel):
    """
    Origin channel of marketing and sales leads (e.g. Website, Referral, Cold Outreach, Trade Show).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Lead Source"
        verbose_name_plural = "Lead Sources"
        ordering = ['name']

    def __str__(self):
        return self.name

class LeadStatus(models.TextChoices):
    NEW = 'new', 'New Lead'
    CONTACTED = 'contacted', 'Contacted'
    QUALIFIED = 'qualified', 'Qualified'
    UNQUALIFIED = 'unqualified', 'Unqualified / Disqualified'
    CONVERTED = 'converted', 'Converted to Customer / Deal'

class Lead(TimeStampedModel, SoftDeleteModel):
    """
    Sales prospect with qualification status and estimated deal value.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'first_name' in kwargs or 'last_name' in kwargs:
                fn = kwargs.pop('first_name', '')
                ln = kwargs.pop('last_name', '')
                kwargs['contact_name'] = f"{fn} {ln}".strip()
            if 'source' in kwargs and isinstance(kwargs['source'], str):
                src_val = kwargs.pop('source')
                source_obj, _ = LeadSource.objects.get_or_create(code=src_val, defaults={'name': src_val.capitalize()})
                kwargs['source'] = source_obj
            if 'lead_code' not in kwargs:
                import uuid
                kwargs['lead_code'] = f"LD-{uuid.uuid4().hex[:8].upper()}"
            if 'title' not in kwargs:
                kwargs['title'] = kwargs.get('company_name') or kwargs.get('contact_name') or "Lead Opportunity"
        super().__init__(*args, **kwargs)

    lead_code = models.CharField(max_length=32, unique=True, db_index=True)
    title = models.CharField(max_length=200, help_text="Summary of opportunity or requirement")
    company_name = models.CharField(max_length=200, blank=True, default='')
    contact_name = models.CharField(max_length=128)
    job_title = models.CharField(max_length=128, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=32, blank=True, default='')
    
    source = models.ForeignKey(LeadSource, on_delete=models.SET_NULL, null=True, blank=True, related_name='leads')
    status = models.CharField(max_length=32, choices=LeadStatus.choices, default=LeadStatus.NEW, db_index=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_leads'
    )
    
    estimated_value = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    confidence_percent = models.PositiveSmallIntegerField(default=20)
    notes = models.TextField(blank=True, default='')
    
    converted_to_customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='converted_leads')
    converted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Lead"
        verbose_name_plural = "Leads"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.lead_code} - {self.contact_name} ({self.company_name or 'Independent'})"

    def get_source_display(self):
        return self.source.name if self.source else "Direct / Unknown"

class PipelineStage(TimeStampedModel):
    """
    Stages in the sales pipeline (e.g. Discovery, Proposal Sent, Negotiation, Contract, Closed Won, Closed Lost).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    order_sequence = models.PositiveSmallIntegerField(default=1)
    win_probability_percent = models.PositiveSmallIntegerField(default=10)
    is_won = models.BooleanField(default=False)
    is_lost = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Pipeline Stage"
        verbose_name_plural = "Pipeline Stages"
        ordering = ['order_sequence']

    def __str__(self):
        return f"{self.order_sequence}. {self.name} ({self.win_probability_percent}%)"

class Opportunity(TimeStampedModel, SoftDeleteModel):
    """
    Qualified sales deal with assigned pipeline stage and expected closing dates.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'probability_percent' in kwargs:
                kwargs.pop('probability_percent')
            if 'stage' in kwargs and isinstance(kwargs['stage'], str):
                stg_code = kwargs['stage']
                stg = PipelineStage.objects.filter(code=stg_code).first()
                if not stg:
                    stg = PipelineStage.objects.create(code=stg_code, name=stg_code.title())
                kwargs['stage'] = stg
        super().__init__(*args, **kwargs)
    opportunity_code = models.CharField(max_length=32, unique=True, db_index=True)
    title = models.CharField(max_length=200)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='opportunities')
    lead = models.ForeignKey(Lead, on_delete=models.SET_NULL, null=True, blank=True, related_name='opportunities')
    stage = models.ForeignKey(PipelineStage, on_delete=models.PROTECT, related_name='opportunities')
    
    deal_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    expected_closing_date = models.DateField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_opportunities'
    )
    notes = models.TextField(blank=True, default='')
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Sales Opportunity"
        verbose_name_plural = "Sales Opportunities"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.opportunity_code} - {self.title} (${self.deal_amount:,.2f}) [{self.stage.name}]"

class ActivityType(models.TextChoices):
    CALL = 'call', 'Phone Call'
    MEETING = 'meeting', 'Meeting'
    EMAIL = 'email', 'Email'
    TASK = 'task', 'Follow-up Task'
    NOTE = 'note', 'Internal Note'

class ActivityLog(TimeStampedModel):
    """
    Communication and activity history logged against customers, leads, or opportunities.
    """
    activity_type = models.CharField(max_length=16, choices=ActivityType.choices, default=ActivityType.CALL)
    title = models.CharField(max_length=200)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True, related_name='activities')
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, null=True, blank=True, related_name='activities')
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, null=True, blank=True, related_name='activities')
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='logged_activities')
    due_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "CRM Activity Log"
        verbose_name_plural = "CRM Activity Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.get_activity_type_display()}] {self.title} by {self.user.username}"
