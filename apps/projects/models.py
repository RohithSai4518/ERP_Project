from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from apps.core.models import TimeStampedModel, SoftDeleteModel
from apps.organization.models import Company
from apps.crm.models import Customer

class ProjectCategory(TimeStampedModel):
    """
    Project domains (e.g. Software Development, Infrastructure, Consulting, Marketing, Internal Operations).
    """
    code = models.CharField(max_length=32, unique=True, db_index=True)
    name = models.CharField(max_length=128)
    description = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        verbose_name = "Project Category"
        verbose_name_plural = "Project Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

class ProjectStatus(models.TextChoices):
    PLANNING = 'planning', 'Planning / Scoping'
    IN_PROGRESS = 'in_progress', 'In Progress'
    ON_HOLD = 'on_hold', 'On Hold'
    COMPLETED = 'completed', 'Completed'
    CANCELLED = 'cancelled', 'Cancelled'

class PriorityLevel(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    URGENT = 'urgent', 'Urgent / Critical'

class Project(TimeStampedModel, SoftDeleteModel):
    """
    Enterprise client or internal project initiative.
    """
    def __init__(self, *args, **kwargs):
        if not args:
            if 'company' not in kwargs and 'company_id' not in kwargs:
                company = Company.objects.first()
                if not company:
                    company = Company.objects.create(name="Default Corp", code="DEF")
                kwargs['company'] = company
        super().__init__(*args, **kwargs)

    project_code = models.CharField(max_length=32, unique=True, db_index=True, help_text="e.g. PRJ-00042")
    name = models.CharField(max_length=200, db_index=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name='projects')
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects')
    category = models.ForeignKey(ProjectCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects')
    
    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='managed_projects'
    )
    
    start_date = models.DateField(default=timezone.now)
    target_end_date = models.DateField(null=True, blank=True)
    actual_end_date = models.DateField(null=True, blank=True)
    
    status = models.CharField(max_length=32, choices=ProjectStatus.choices, default=ProjectStatus.PLANNING, db_index=True)
    priority = models.CharField(max_length=16, choices=PriorityLevel.choices, default=PriorityLevel.MEDIUM)
    
    budget = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    actual_cost = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    progress_percent = models.PositiveSmallIntegerField(default=0)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Project"
        verbose_name_plural = "Projects"
        ordering = ['-start_date', 'name']

    def __str__(self):
        return f"{self.project_code} - {self.name} [{self.get_status_display()}]"

class ProjectMember(TimeStampedModel):
    """
    Assigned team member on a project with specific billing/cost rate.
    """
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_memberships')
    role_in_project = models.CharField(max_length=64, default='Contributor')
    hourly_rate = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('50.00'))

    class Meta:
        verbose_name = "Project Member"
        verbose_name_plural = "Project Members"
        unique_together = ('project', 'user')

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} on {self.project.project_code}"

class ProjectMilestone(TimeStampedModel):
    """
    Key milestone deliverable on project roadmap.
    """
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=200)
    due_date = models.DateField()
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Project Milestone"
        verbose_name_plural = "Project Milestones"
        ordering = ['due_date']

    def __str__(self):
        status = "COMPLETED" if self.is_completed else "PENDING"
        return f"{self.project.project_code} -> {self.title} [{status}]"

class TaskStatus(models.TextChoices):
    BACKLOG = 'backlog', 'Backlog'
    TODO = 'todo', 'To Do'
    IN_PROGRESS = 'in_progress', 'In Progress'
    REVIEW = 'review', 'Under Review'
    DONE = 'done', 'Done / Completed'

class Task(TimeStampedModel, SoftDeleteModel):
    """
    Individual task unit assigned to project members with time estimates and sprint tracking.
    """
    task_code = models.CharField(max_length=32, unique=True, db_index=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    milestone = models.ForeignKey(ProjectMilestone, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    
    title = models.CharField(max_length=255)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks'
    )
    status = models.CharField(max_length=32, choices=TaskStatus.choices, default=TaskStatus.TODO, db_index=True)
    priority = models.CharField(max_length=16, choices=PriorityLevel.choices, default=PriorityLevel.MEDIUM)
    
    estimated_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    actual_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    due_date = models.DateField(null=True, blank=True)
    
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Task"
        verbose_name_plural = "Tasks"
        ordering = ['due_date', '-created_at']

    def __str__(self):
        return f"{self.task_code} - {self.title} [{self.get_status_display()}]"

class Timesheet(TimeStampedModel):
    """
    Logged work hours against project tasks for productivity and billing.
    """
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='timesheets')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='logged_timesheets')
    date = models.DateField(default=timezone.now, db_index=True)
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    is_billable = models.BooleanField(default=True)
    description = models.TextField()

    class Meta:
        verbose_name = "Timesheet Log"
        verbose_name_plural = "Timesheet Logs"
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.user.username}: {self.hours} hrs on {self.task.task_code} ({self.date})"
