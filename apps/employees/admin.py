from django.contrib import admin
from .models import Employee, EmergencyContact, EmployeeDocument, EmployeeSkill, EmployeeQualification, EmployeeHistory

class EmergencyContactInline(admin.TabularInline):
    model = EmergencyContact
    extra = 0

class EmployeeDocumentInline(admin.TabularInline):
    model = EmployeeDocument
    extra = 0

class EmployeeSkillInline(admin.TabularInline):
    model = EmployeeSkill
    extra = 0

class EmployeeHistoryInline(admin.TabularInline):
    model = EmployeeHistory
    extra = 0
    readonly_fields = ('effective_date', 'change_type', 'previous_value', 'new_value', 'remarks')

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'get_full_name', 'department', 'job_position', 'employment_type', 'status', 'date_of_joining', 'work_email')
    list_filter = ('company', 'department', 'job_position', 'employment_type', 'status')
    search_fields = ('employee_id', 'first_name', 'last_name', 'work_email', 'national_id')
    inlines = [EmergencyContactInline, EmployeeDocumentInline, EmployeeSkillInline, EmployeeHistoryInline]
