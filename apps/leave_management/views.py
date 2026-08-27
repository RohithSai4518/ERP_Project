from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q
from apps.employees.models import Employee
from .models import LeaveType, LeaveAllocation, LeaveRequest, LeaveRequestStatus, HolidayCalendar
from .forms import LeaveRequestForm, LeaveTypeForm, HolidayCalendarForm
from .services import LeaveService

class LeaveRequestListView(LoginRequiredMixin, ListView):
    model = LeaveRequest
    template_name = 'leave_management/leave_list.html'
    context_object_name = 'leave_requests'
    paginate_by = 25

    def get_queryset(self):
        qs = LeaveRequest.objects.select_related('employee', 'leave_type', 'approver').all().order_by('-created_at')
        status = self.request.GET.get('status')
        leave_type = self.request.GET.get('leave_type')
        q = self.request.GET.get('q')

        if status:
            qs = qs.filter(status=status)
        if leave_type:
            qs = qs.filter(leave_type_id=leave_type)
        if q:
            qs = qs.filter(
                Q(employee__employee_id__icontains=q) |
                Q(employee__first_name__icontains=q) |
                Q(employee__last_name__icontains=q) |
                Q(reason__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['leave_types'] = LeaveType.objects.filter(is_active=True)
        ctx['statuses'] = LeaveRequestStatus.choices
        ctx['pending_count'] = LeaveRequest.objects.filter(status=LeaveRequestStatus.PENDING).count()
        return ctx

class MyLeaveView(LoginRequiredMixin, View):
    template_name = 'leave_management/my_leaves.html'

    def get(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        current_year = timezone.now().year
        allocations = []
        my_requests = []
        form = LeaveRequestForm()

        if emp:
            allocations = LeaveAllocation.objects.filter(employee=emp, year=current_year).select_related('leave_type')
            my_requests = LeaveRequest.objects.filter(employee=emp).select_related('leave_type').order_by('-created_at')

        return render(request, self.template_name, {
            'employee': emp,
            'allocations': allocations,
            'my_requests': my_requests,
            'form': form,
            'current_year': current_year,
        })

    def post(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        if not emp:
            messages.error(request, "No employee record associated with your user.")
            return redirect('leave_management:my_leaves')

        form = LeaveRequestForm(request.POST, request.FILES)
        if form.is_valid():
            req, err = LeaveService.submit_leave_request(
                employee=emp,
                leave_type=form.cleaned_data['leave_type'],
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'],
                reason=form.cleaned_data['reason'],
                half_day=form.cleaned_data['half_day_option'],
                attachment=form.cleaned_data.get('attachment')
            )
            if req:
                messages.success(request, f"Leave application for {req.total_days} day(s) submitted successfully.")
                return redirect('leave_management:my_leaves')
            else:
                messages.error(request, err or "Unable to submit leave application.")

        current_year = timezone.now().year
        allocations = LeaveAllocation.objects.filter(employee=emp, year=current_year).select_related('leave_type')
        my_requests = LeaveRequest.objects.filter(employee=emp).select_related('leave_type').order_by('-created_at')
        return render(request, self.template_name, {
            'employee': emp,
            'allocations': allocations,
            'my_requests': my_requests,
            'form': form,
            'current_year': current_year,
        })

class ApproveLeaveView(LoginRequiredMixin, View):
    def post(self, request, pk):
        leave_req = get_object_or_404(LeaveRequest, pk=pk)
        LeaveService.approve_leave_request(leave_req, request.user)
        messages.success(request, f"Leave request for {leave_req.employee.get_full_name()} approved.")
        return redirect('leave_management:leave_list')

class RejectLeaveView(LoginRequiredMixin, View):
    def post(self, request, pk):
        leave_req = get_object_or_404(LeaveRequest, pk=pk)
        reason = request.POST.get('rejection_reason', '')
        LeaveService.reject_leave_request(leave_req, request.user, reason)
        messages.warning(request, f"Leave request for {leave_req.employee.get_full_name()} rejected.")
        return redirect('leave_management:leave_list')

class LeaveTypeListView(LoginRequiredMixin, ListView):
    model = LeaveType
    template_name = 'leave_management/leave_type_list.html'
    context_object_name = 'leave_types'

class LeaveTypeCreateView(LoginRequiredMixin, CreateView):
    model = LeaveType
    form_class = LeaveTypeForm
    template_name = 'leave_management/leave_type_form.html'
    success_url = reverse_lazy('leave_management:type_list')

class LeaveTypeUpdateView(LoginRequiredMixin, UpdateView):
    model = LeaveType
    form_class = LeaveTypeForm
    template_name = 'leave_management/leave_type_form.html'
    success_url = reverse_lazy('leave_management:type_list')

class HolidayListView(LoginRequiredMixin, ListView):
    model = HolidayCalendar
    template_name = 'leave_management/holiday_list.html'
    context_object_name = 'holidays'
    ordering = ['holiday_date']
