from django.contrib import admin
from .models import ProjectCategory, Project, ProjectMember, ProjectMilestone, Task, Timesheet

class ProjectMemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 0

class ProjectMilestoneInline(admin.TabularInline):
    model = ProjectMilestone
    extra = 0

class TaskInline(admin.TabularInline):
    model = Task
    extra = 0

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('project_code', 'name', 'customer', 'project_manager', 'status', 'priority', 'budget', 'actual_cost', 'progress_percent')
    list_filter = ('status', 'priority', 'category')
    search_fields = ('project_code', 'name', 'customer__name')
    inlines = [ProjectMemberInline, ProjectMilestoneInline, TaskInline]

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('task_code', 'title', 'project', 'assigned_to', 'status', 'priority', 'estimated_hours', 'actual_hours', 'due_date')
    list_filter = ('status', 'priority')
    search_fields = ('task_code', 'title', 'project__name')

@admin.register(Timesheet)
class TimesheetAdmin(admin.ModelAdmin):
    list_display = ('task', 'user', 'date', 'hours', 'is_billable')
    list_filter = ('date', 'is_billable')
