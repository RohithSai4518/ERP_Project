from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum, Count
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from .models import Customer, CustomerContact, CustomerAddress, CustomerCategory, Lead, Opportunity, PipelineStage, ActivityLog, LeadStatus, CustomerStatus
from .forms import CustomerForm, CustomerContactForm, CustomerAddressForm, LeadForm, OpportunityForm, ActivityLogForm
from .services import CRMService

class CustomerListView(LoginRequiredMixin, ListView):
    model = Customer
    template_name = 'crm/customer_list.html'
    context_object_name = 'customers'
    paginate_by = 25

    def get_queryset(self):
        qs = Customer.objects.select_related('category', 'assigned_sales_rep').all().order_by('name')
        q = self.request.GET.get('q')
        cat = self.request.GET.get('category')
        status = self.request.GET.get('status')

        if q:
            qs = qs.filter(
                Q(customer_code__icontains=q) |
                Q(name__icontains=q) |
                Q(email__icontains=q) |
                Q(phone__icontains=q)
            )
        if cat:
            qs = qs.filter(category_id=cat)
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = CustomerCategory.objects.all()
        ctx['statuses'] = CustomerStatus.choices
        ctx['total_customers'] = Customer.objects.count()
        return ctx

class CustomerDetailView(LoginRequiredMixin, DetailView):
    model = Customer
    template_name = 'crm/customer_detail.html'
    context_object_name = 'customer'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        c = self.object
        ctx['contacts'] = c.contacts.all()
        ctx['addresses'] = c.addresses.all()
        ctx['opportunities'] = c.opportunities.select_related('stage').all()
        ctx['activities'] = c.activities.select_related('user').all()
        ctx['contact_form'] = CustomerContactForm()
        ctx['address_form'] = CustomerAddressForm()
        ctx['activity_form'] = ActivityLogForm()
        return ctx

class CustomerCreateView(LoginRequiredMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'crm/customer_form.html'

    def form_valid(self, form):
        customer = form.save(commit=False)
        if not customer.customer_code:
            customer.customer_code = NumberingSequenceService.generate_next_code('customer', custom_prefix='CUST-')
        if not hasattr(customer, 'company') or not customer.company:
            customer.company = OrganizationService.get_default_company()
        customer.save()
        messages.success(self.request, f"Customer '{customer.name}' ({customer.customer_code}) created successfully.")
        return redirect('crm:customer_detail', pk=customer.pk)

class CustomerUpdateView(LoginRequiredMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'crm/customer_form.html'

    def form_valid(self, form):
        customer = form.save()
        messages.success(self.request, f"Customer '{customer.name}' updated.")
        return redirect('crm:customer_detail', pk=customer.pk)

class LeadListView(LoginRequiredMixin, ListView):
    model = Lead
    template_name = 'crm/lead_list.html'
    context_object_name = 'leads'
    paginate_by = 25

    def get_queryset(self):
        qs = Lead.objects.select_related('source', 'assigned_to').all().order_by('-created_at')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(lead_code__icontains=q) |
                Q(title__icontains=q) |
                Q(company_name__icontains=q) |
                Q(contact_name__icontains=q) |
                Q(email__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = LeadStatus.choices
        ctx['new_leads_count'] = Lead.objects.filter(status=LeadStatus.NEW).count()
        return ctx

class LeadCreateView(LoginRequiredMixin, CreateView):
    model = Lead
    form_class = LeadForm
    template_name = 'crm/lead_form.html'

    def form_valid(self, form):
        lead = form.save(commit=False)
        lead.lead_code = NumberingSequenceService.generate_next_code('lead', custom_prefix='LEAD-')
        lead.save()
        messages.success(self.request, f"Lead '{lead.title}' ({lead.lead_code}) registered.")
        return redirect('crm:lead_list')

class LeadConvertView(LoginRequiredMixin, View):
    def post(self, request, pk):
        lead = get_object_or_404(Lead, pk=pk)
        deal_title = request.POST.get('deal_title') or lead.title
        customer, opp = CRMService.convert_lead(lead, deal_title=deal_title, user=request.user)
        messages.success(request, f"Lead successfully converted! Created Customer '{customer.name}' and Opportunity '{opp.opportunity_code}'.")
        return redirect('crm:opportunity_kanban')

class OpportunityKanbanView(LoginRequiredMixin, View):
    template_name = 'crm/pipeline_kanban.html'

    def get(self, request):
        kanban_data = CRMService.get_pipeline_kanban_data()
        total_pipeline = Opportunity.objects.aggregate(total=Sum('deal_amount'))['total'] or 0
        total_deals = Opportunity.objects.count()
        return render(request, self.template_name, {
            'kanban_data': kanban_data,
            'total_pipeline': total_pipeline,
            'total_deals': total_deals,
        })

class OpportunityCreateView(LoginRequiredMixin, CreateView):
    model = Opportunity
    form_class = OpportunityForm
    template_name = 'crm/opportunity_form.html'

    def form_valid(self, form):
        opp = form.save(commit=False)
        opp.opportunity_code = NumberingSequenceService.generate_next_code('opportunity', custom_prefix='OPP-')
        opp.save()
        messages.success(self.request, f"Opportunity '{opp.title}' ({opp.opportunity_code}) created.")
        return redirect('crm:opportunity_kanban')

class AddCustomerContactView(LoginRequiredMixin, View):
    def post(self, request, pk):
        customer = get_object_or_404(Customer, pk=pk)
        form = CustomerContactForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.customer = customer
            contact.save()
            messages.success(request, "Contact added successfully.")
        return redirect('crm:customer_detail', pk=pk)

class AddCustomerAddressView(LoginRequiredMixin, View):
    def post(self, request, pk):
        customer = get_object_or_404(Customer, pk=pk)
        form = CustomerAddressForm(request.POST)
        if form.is_valid():
            addr = form.save(commit=False)
            addr.customer = customer
            addr.save()
            messages.success(request, "Address added successfully.")
        return redirect('crm:customer_detail', pk=pk)
