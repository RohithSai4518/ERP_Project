from django import forms
from .models import DailyAttendance, AttendanceShift

class DailyAttendanceForm(forms.ModelForm):
    class Meta:
        model = DailyAttendance
        fields = ('employee', 'date', 'shift', 'check_in_time', 'check_out_time', 'status', 'verification_mode', 'notes')
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'shift': forms.Select(attrs={'class': 'form-select'}),
            'check_in_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'check_out_time': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'verification_mode': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class AttendanceShiftForm(forms.ModelForm):
    class Meta:
        model = AttendanceShift
        fields = ('code', 'name', 'start_time', 'end_time', 'grace_period_minutes', 'half_day_threshold_hours', 'full_day_threshold_hours', 'is_night_shift', 'is_active')
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'grace_period_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'half_day_threshold_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'full_day_threshold_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_night_shift': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
