from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.utils import timezone
from apps.employees.models import Employee
from .models import (
    SalaryComponent, SalaryStructure, SalaryStructureItem,
    EmployeeSalaryAssignment, PayrollPeriod, PayrollPeriodStatus,
    Payslip, PayslipItem, BonusDeductionEntry
)
from .forms import SalaryComponentForm, SalaryStructureForm, EmployeeSalaryAssignmentForm, PayrollPeriodForm
from .services import PayrollBatchService, PayrollCalculationEngine

class PayrollPeriodListView(LoginRequiredMixin, ListView):
    model = PayrollPeriod
    template_name = 'payroll/payroll_list.html'
    context_object_name = 'periods'

    def get_queryset(self):
        return PayrollPeriod.objects.select_related('company', 'processed_by').all().order_by('-period_year', '-period_month')

class PayrollPeriodDetailView(LoginRequiredMixin, DetailView):
    model = PayrollPeriod
    template_name = 'payroll/payroll_detail.html'
    context_object_name = 'period'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['payslips'] = self.object.payslips.select_related('employee', 'employee__department', 'employee__job_position').all()
        return ctx

class PayrollPeriodCreateView(LoginRequiredMixin, CreateView):
    model = PayrollPeriod
    form_class = PayrollPeriodForm
    template_name = 'payroll/payroll_form.html'
    success_url = reverse_lazy('payroll:payroll_list')

    def form_valid(self, form):
        period = form.save()
        messages.success(self.request, f"Payroll period '{period.name}' created.")
        return redirect('payroll:payroll_detail', pk=period.pk)

class ProcessPayrollBatchView(LoginRequiredMixin, View):
    def post(self, request, pk):
        period = get_object_or_404(PayrollPeriod, pk=pk)
        PayrollBatchService.process_payroll_period(period, request.user)
        messages.success(request, f"Payroll period '{period.name}' calculated successfully for {period.total_employees} employees. Total Net: ${period.total_net_pay:,.2f}.")
        return redirect('payroll:payroll_detail', pk=pk)

class DisbursePayrollBatchView(LoginRequiredMixin, View):
    def post(self, request, pk):
        period = get_object_or_404(PayrollPeriod, pk=pk)
        PayrollBatchService.disburse_payroll(period)
        messages.success(request, f"Payroll period '{period.name}' disbursed and payslips published.")
        return redirect('payroll:payroll_detail', pk=pk)

class PayslipDetailView(LoginRequiredMixin, DetailView):
    model = Payslip
    template_name = 'payroll/payslip_detail.html'
    context_object_name = 'payslip'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ps = self.object
        ctx['earnings'] = ps.items.filter(component_type='earning')
        ctx['deductions'] = ps.items.filter(component_type='deduction')
        return ctx

class MyPayslipsView(LoginRequiredMixin, View):
    template_name = 'payroll/my_payslips.html'

    def get(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        payslips = []
        if emp:
            payslips = Payslip.objects.filter(employee=emp, is_published=True).select_related('payroll_period').order_by('-payroll_period__period_year', '-payroll_period__period_month')
        return render(request, self.template_name, {
            'employee': emp,
            'payslips': payslips,
        })

class SalaryStructureListView(LoginRequiredMixin, ListView):
    model = SalaryStructure
    template_name = 'payroll/structure_list.html'
    context_object_name = 'structures'

class SalaryStructureCreateView(LoginRequiredMixin, CreateView):
    model = SalaryStructure
    form_class = SalaryStructureForm
    template_name = 'payroll/structure_form.html'
    success_url = reverse_lazy('payroll:structure_list')

class SalaryStructureUpdateView(LoginRequiredMixin, UpdateView):
    model = SalaryStructure
    form_class = SalaryStructureForm
    template_name = 'payroll/structure_form.html'
    success_url = reverse_lazy('payroll:structure_list')

class SalaryComponentListView(LoginRequiredMixin, ListView):
    model = SalaryComponent
    template_name = 'payroll/component_list.html'
    context_object_name = 'components'

class SalaryComponentCreateView(LoginRequiredMixin, CreateView):
    model = SalaryComponent
    form_class = SalaryComponentForm
    template_name = 'payroll/component_form.html'
    success_url = reverse_lazy('payroll:component_list')

class SalaryComponentUpdateView(LoginRequiredMixin, UpdateView):
    model = SalaryComponent
    form_class = SalaryComponentForm
    template_name = 'payroll/component_form.html'
    success_url = reverse_lazy('payroll:component_list')
