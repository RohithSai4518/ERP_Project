from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from apps.notifications.services import NotificationService
from .models import Project, ProjectMember, Task, TaskStatus, Timesheet, ProjectMilestone

class ProjectService:
    """
    Business logic for project delivery, task progress tracking, and timesheet logging.
    """

    @classmethod
    @transaction.atomic
    def create_project(cls, data: dict, manager) -> Project:
        """
        Creates project and registers manager as primary team lead.
        """
        if not data.get('project_code'):
            data['project_code'] = NumberingSequenceService.generate_next_code('project', custom_prefix='PRJ-')

        if not data.get('company'):
            data['company'] = OrganizationService.get_default_company()

        project = Project.objects.create(project_manager=manager, **data)

        # Add manager as member
        ProjectMember.objects.create(
            project=project,
            user=manager,
            role_in_project='Project Lead / Manager'
        )

        return project

    @classmethod
    @transaction.atomic
    def create_task(cls, project: Project, title: str, assigned_to=None, estimated_hours: Decimal = Decimal('0.00'), due_date=None, description: str = '', milestone=None) -> Task:
        """
        Creates a task and dispatches notification to assigned team member.
        """
        task_code = NumberingSequenceService.generate_next_code('task', custom_prefix='TSK-')

        task = Task.objects.create(
            task_code=task_code,
            project=project,
            milestone=milestone,
            title=title,
            assigned_to=assigned_to,
            estimated_hours=estimated_hours,
            due_date=due_date,
            description=description,
            status=TaskStatus.TODO
        )

        if assigned_to:
            NotificationService.send_notification(
                recipient=assigned_to,
                title="New Task Assigned",
                message=f"You were assigned task '{task.title}' ({task.task_code}) in project {project.name}.",
                category='task',
                link_url=f"/projects/{project.pk}/"
            )

        cls._recalculate_project_progress(project)
        return task

    @classmethod
    @transaction.atomic
    def log_timesheet(cls, task: Task, user, hours: Decimal, description: str, log_date=None) -> Timesheet:
        """
        Records timesheet hours and updates task actual hours and project cost.
        """
        if hours <= Decimal('0.00'):
            raise ValueError("Timesheet hours must be positive.")

        ts = Timesheet.objects.create(
            task=task,
            user=user,
            date=log_date or timezone.now().date(),
            hours=hours,
            description=description
        )

        # Update task actual hours
        task.actual_hours += hours
        task.save(update_fields=['actual_hours', 'updated_at'])

        # Update project actual cost
        member = ProjectMember.objects.filter(project=task.project, user=user).first()
        rate = member.hourly_rate if member else Decimal('50.00')
        cost_addition = hours * rate

        project = task.project
        project.actual_cost += cost_addition
        project.save(update_fields=['actual_cost', 'updated_at'])

        return ts

    @classmethod
    @transaction.atomic
    def update_task_status(cls, task: Task, new_status: str) -> Task:
        """
        Updates task status and recalculates project progress percentage.
        """
        task.status = new_status
        if new_status == TaskStatus.DONE:
            task.is_completed = True
            task.completed_at = timezone.now()
        else:
            task.is_completed = False
            task.completed_at = None

        task.save(update_fields=['status', 'is_completed', 'completed_at', 'updated_at'])
        cls._recalculate_project_progress(task.project)
        return task

    @classmethod
    def _recalculate_project_progress(cls, project: Project):
        """Calculates project completion percentage based on tasks."""
        total = project.tasks.count()
        if total > 0:
            completed = project.tasks.filter(is_completed=True).count()
            percent = int((completed / total) * 100)
            project.progress_percent = percent
            project.save(update_fields=['progress_percent', 'updated_at'])

    @classmethod
    def get_project_kanban(cls, project: Project) -> dict:
        """Returns tasks categorized by status for project Kanban board."""
        tasks = project.tasks.select_related('assigned_to').all()
        return {
            'todo': [t for t in tasks if t.status in (TaskStatus.BACKLOG, TaskStatus.TODO)],
            'in_progress': [t for t in tasks if t.status == TaskStatus.IN_PROGRESS],
            'review': [t for t in tasks if t.status == TaskStatus.REVIEW],
            'done': [t for t in tasks if t.status == TaskStatus.DONE],
        }
