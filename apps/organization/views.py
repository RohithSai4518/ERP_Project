from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Q
from .models import Company, Branch, Department, Team, JobPosition, FiscalYear, AccountingPeriod, BusinessLocation, TaxConfiguration, CurrencyConfiguration
from .forms import CompanyForm, BranchForm, DepartmentForm, JobPositionForm, TaxConfigurationForm, CurrencyConfigurationForm

class CompanyListView(LoginRequiredMixin, ListView):
    model = Company
    template_name = 'organization/company_list.html'
    context_object_name = 'companies'

class CompanyDetailView(LoginRequiredMixin, DetailView):
    model = Company
    template_name = 'organization/company_detail.html'
    context_object_name = 'company'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['branches'] = self.object.branches.all()
        ctx['departments'] = self.object.departments.all()
        ctx['fiscal_years'] = self.object.fiscal_years.all()
        ctx['taxes'] = self.object.taxes.all()
        return ctx

class CompanyUpdateView(LoginRequiredMixin, UpdateView):
    model = Company
    form_class = CompanyForm
    template_name = 'organization/company_form.html'
    success_url = reverse_lazy('organization:company_list')

    def form_valid(self, form):
        messages.success(self.request, "Company profile updated successfully.")
        return super().form_valid(form)

class BranchListView(LoginRequiredMixin, ListView):
    model = Branch
    template_name = 'organization/branch_list.html'
    context_object_name = 'branches'

class BranchCreateView(LoginRequiredMixin, CreateView):
    model = Branch
    form_class = BranchForm
    template_name = 'organization/branch_form.html'
    success_url = reverse_lazy('organization:branch_list')

    def form_valid(self, form):
        messages.success(self.request, "Branch created successfully.")
        return super().form_valid(form)

class BranchUpdateView(LoginRequiredMixin, UpdateView):
    model = Branch
    form_class = BranchForm
    template_name = 'organization/branch_form.html'
    success_url = reverse_lazy('organization:branch_list')

class DepartmentListView(LoginRequiredMixin, ListView):
    model = Department
    template_name = 'organization/department_list.html'
    context_object_name = 'departments'

    def get_queryset(self):
        return Department.objects.select_related('company', 'branch', 'parent', 'manager').all()

class DepartmentCreateView(LoginRequiredMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'organization/department_form.html'
    success_url = reverse_lazy('organization:department_list')

class DepartmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'organization/department_form.html'
    success_url = reverse_lazy('organization:department_list')

class JobPositionListView(LoginRequiredMixin, ListView):
    model = JobPosition
    template_name = 'organization/job_position_list.html'
    context_object_name = 'positions'

    def get_queryset(self):
        return JobPosition.objects.select_related('department').all()

class JobPositionCreateView(LoginRequiredMixin, CreateView):
    model = JobPosition
    form_class = JobPositionForm
    template_name = 'organization/job_position_form.html'
    success_url = reverse_lazy('organization:position_list')

class JobPositionUpdateView(LoginRequiredMixin, UpdateView):
    model = JobPosition
    form_class = JobPositionForm
    template_name = 'organization/job_position_form.html'
    success_url = reverse_lazy('organization:position_list')

class FiscalYearListView(LoginRequiredMixin, ListView):
    model = FiscalYear
    template_name = 'organization/fiscal_year_list.html'
    context_object_name = 'fiscal_years'

    def get_queryset(self):
        return FiscalYear.objects.prefetch_related('periods').all().order_by('-start_date')

class TaxConfigurationListView(LoginRequiredMixin, ListView):
    model = TaxConfiguration
    template_name = 'organization/tax_list.html'
    context_object_name = 'taxes'

class TaxConfigurationCreateView(LoginRequiredMixin, CreateView):
    model = TaxConfiguration
    form_class = TaxConfigurationForm
    template_name = 'organization/tax_form.html'
    success_url = reverse_lazy('organization:tax_list')

class TaxConfigurationUpdateView(LoginRequiredMixin, UpdateView):
    model = TaxConfiguration
    form_class = TaxConfigurationForm
    template_name = 'organization/tax_form.html'
    success_url = reverse_lazy('organization:tax_list')

class CurrencyListView(LoginRequiredMixin, ListView):
    model = CurrencyConfiguration
    template_name = 'organization/currency_list.html'
    context_object_name = 'currencies'

class CurrencyCreateView(LoginRequiredMixin, CreateView):
    model = CurrencyConfiguration
    form_class = CurrencyConfigurationForm
    template_name = 'organization/currency_form.html'
    success_url = reverse_lazy('organization:currency_list')

class CurrencyUpdateView(LoginRequiredMixin, UpdateView):
    model = CurrencyConfiguration
    form_class = CurrencyConfigurationForm
    template_name = 'organization/currency_form.html'
    success_url = reverse_lazy('organization:currency_list')
