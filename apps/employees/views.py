from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from apps.core.services import NumberingSequenceService
from apps.organization.models import Company, Department, JobPosition, Branch
from .models import Employee, EmergencyContact, EmployeeDocument, EmployeeSkill, EmployeeQualification, EmployeeHistory, EmploymentStatus
from .forms import EmployeeForm, EmergencyContactForm, EmployeeDocumentForm
from .services import EmployeeService

class EmployeeListView(LoginRequiredMixin, ListView):
    model = Employee
    template_name = 'employees/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 25

    def get_queryset(self):
        qs = Employee.objects.select_related('department', 'job_position', 'branch', 'company').all().order_by('employee_id')
        q = self.request.GET.get('q')
        department = self.request.GET.get('department')
        status = self.request.GET.get('status')
        branch = self.request.GET.get('branch')

        if q:
            qs = qs.filter(
                Q(employee_id__icontains=q) |
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(work_email__icontains=q) |
                Q(job_position__title__icontains=q)
            )
        if department:
            qs = qs.filter(department_id=department)
        if status:
            qs = qs.filter(status=status)
        if branch:
            qs = qs.filter(branch_id=branch)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['departments'] = Department.objects.filter(is_active=True)
        ctx['branches'] = Branch.objects.filter(is_active=True)
        ctx['statuses'] = EmploymentStatus.choices
        ctx['total_count'] = Employee.objects.count()
        ctx['active_count'] = Employee.objects.filter(status=EmploymentStatus.ACTIVE).count()
        return ctx

class EmployeeDetailView(LoginRequiredMixin, DetailView):
    model = Employee
    template_name = 'employees/employee_detail.html'
    context_object_name = 'employee'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        emp = self.object
        ctx['emergency_contacts'] = emp.emergency_contacts.all()
        ctx['documents'] = emp.documents.all()
        ctx['skills'] = emp.skills.all()
        ctx['qualifications'] = emp.qualifications.all()
        ctx['history'] = emp.history.all()
        ctx['contact_form'] = EmergencyContactForm()
        ctx['document_form'] = EmployeeDocumentForm()
        return ctx

class EmployeeCreateView(LoginRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/employee_form.html'

    def form_valid(self, form):
        emp = form.save(commit=False)
        if not emp.employee_id:
            emp.employee_id = NumberingSequenceService.generate_next_code('employee', custom_prefix='EMP-')
        emp.save()
        messages.success(self.request, f"Employee {emp.get_full_name()} ({emp.employee_id}) created successfully.")
        return redirect('employees:employee_detail', pk=emp.pk)

class EmployeeUpdateView(LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/employee_form.html'

    def form_valid(self, form):
        emp = form.save()
        messages.success(self.request, f"Employee details for {emp.get_full_name()} updated.")
        return redirect('employees:employee_detail', pk=emp.pk)

class OrgChartView(LoginRequiredMixin, View):
    template_name = 'employees/org_chart.html'

    def get(self, request):
        company = Company.objects.filter(is_active=True).first()
        chart_data = EmployeeService.get_org_chart_tree(company) if company else []
        return render(request, self.template_name, {
            'chart_data': chart_data,
            'company': company
        })

class AddEmergencyContactView(LoginRequiredMixin, View):
    def post(self, request, pk):
        emp = get_object_or_404(Employee, pk=pk)
        form = EmergencyContactForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.employee = emp
            contact.save()
            messages.success(request, "Emergency contact added successfully.")
        else:
            messages.error(request, "Failed to add emergency contact. Please check input.")
        return redirect('employees:employee_detail', pk=pk)

class AddEmployeeDocumentView(LoginRequiredMixin, View):
    def post(self, request, pk):
        emp = get_object_or_404(Employee, pk=pk)
        form = EmployeeDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.employee = emp
            doc.save()
            messages.success(request, f"Document '{doc.title}' uploaded successfully.")
        else:
            messages.error(request, "Failed to upload document.")
        return redirect('employees:employee_detail', pk=pk)
