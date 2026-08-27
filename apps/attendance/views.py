from datetime import datetime, date
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q, Count, Avg, Sum
from apps.employees.models import Employee
from .models import DailyAttendance, AttendanceShift, AttendancePunch, MonthlyAttendanceSummary, AttendanceStatus
from .forms import DailyAttendanceForm, AttendanceShiftForm
from .services import AttendanceService

class AttendanceListView(LoginRequiredMixin, ListView):
    model = DailyAttendance
    template_name = 'attendance/attendance_list.html'
    context_object_name = 'attendances'
    paginate_by = 30

    def get_queryset(self):
        qs = DailyAttendance.objects.select_related('employee', 'shift', 'employee__department').all().order_by('-date', 'employee__employee_id')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        date_filter = self.request.GET.get('date') or str(timezone.now().date())
        dept = self.request.GET.get('department')

        if date_filter:
            qs = qs.filter(date=date_filter)
        if q:
            qs = qs.filter(
                Q(employee__employee_id__icontains=q) |
                Q(employee__first_name__icontains=q) |
                Q(employee__last_name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        if dept:
            qs = qs.filter(employee__department_id=dept)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        selected_date = self.request.GET.get('date') or str(timezone.now().date())
        ctx['selected_date'] = selected_date
        ctx['statuses'] = AttendanceStatus.choices
        
        # Daily metrics
        records_today = DailyAttendance.objects.filter(date=selected_date)
        ctx['total_present'] = records_today.filter(status=AttendanceStatus.PRESENT).count()
        ctx['total_absent'] = records_today.filter(status=AttendanceStatus.ABSENT).count()
        ctx['total_half_day'] = records_today.filter(status=AttendanceStatus.HALF_DAY).count()
        ctx['total_late'] = records_today.filter(late_minutes__gt=0).count()
        return ctx

class AttendanceCheckInView(LoginRequiredMixin, View):
    def post(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        if not emp:
            messages.error(request, "No employee record linked to your user account.")
            return redirect('attendance:attendance_list')

        ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
        attendance = AttendanceService.check_in(employee=emp, ip_address=ip)
        messages.success(request, f"Successfully checked in at {attendance.check_in_time.strftime('%H:%M:%S')}.")
        return redirect('attendance:my_attendance')

class AttendanceCheckOutView(LoginRequiredMixin, View):
    def post(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        if not emp:
            messages.error(request, "No employee record linked to your user account.")
            return redirect('attendance:attendance_list')

        ip = request.META.get('REMOTE_ADDR', '127.0.0.1')
        attendance = AttendanceService.check_out(employee=emp, ip_address=ip)
        messages.success(request, f"Successfully checked out at {attendance.check_out_time.strftime('%H:%M:%S')}. Total working hours: {attendance.total_working_hours} hrs.")
        return redirect('attendance:my_attendance')

class MyAttendanceView(LoginRequiredMixin, View):
    template_name = 'attendance/my_attendance.html'

    def get(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        today = timezone.now().date()
        today_record = None
        recent_records = []

        if emp:
            today_record = DailyAttendance.objects.filter(employee=emp, date=today).first()
            recent_records = DailyAttendance.objects.filter(employee=emp).order_by('-date')[:30]

        return render(request, self.template_name, {
            'employee': emp,
            'today_record': today_record,
            'recent_records': recent_records,
            'today': today
        })

class ShiftListView(LoginRequiredMixin, ListView):
    model = AttendanceShift
    template_name = 'attendance/shift_list.html'
    context_object_name = 'shifts'

class ShiftCreateView(LoginRequiredMixin, CreateView):
    model = AttendanceShift
    form_class = AttendanceShiftForm
    template_name = 'attendance/shift_form.html'
    success_url = reverse_lazy('attendance:shift_list')

class ShiftUpdateView(LoginRequiredMixin, UpdateView):
    model = AttendanceShift
    form_class = AttendanceShiftForm
    template_name = 'attendance/shift_form.html'
    success_url = reverse_lazy('attendance:shift_list')
