from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from .models import Project, Task, Timesheet, ProjectMilestone, ProjectStatus, PriorityLevel, TaskStatus
from .forms import ProjectForm, TaskForm, TimesheetForm
from .services import ProjectService

class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = 25

    def get_queryset(self):
        qs = Project.objects.select_related('customer', 'project_manager', 'category').all().order_by('-start_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(project_code__icontains=q) |
                Q(name__icontains=q) |
                Q(customer__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = ProjectStatus.choices
        ctx['total_projects'] = Project.objects.count()
        return ctx

class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = 'projects/project_detail.html'
    context_object_name = 'project'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = self.object
        ctx['kanban'] = ProjectService.get_project_kanban(p)
        ctx['milestones'] = p.milestones.all()
        ctx['members'] = p.members.select_related('user').all()
        ctx['task_form'] = TaskForm()
        ctx['timesheet_form'] = TimesheetForm()
        return ctx

class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def form_valid(self, form):
        project = ProjectService.create_project(form.cleaned_data, self.request.user)
        messages.success(self.request, f"Project '{project.name}' ({project.project_code}) created successfully.")
        return redirect('projects:project_detail', pk=project.pk)

class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def form_valid(self, form):
        project = form.save()
        messages.success(self.request, f"Project '{project.name}' updated.")
        return redirect('projects:project_detail', pk=project.pk)

class AddTaskView(LoginRequiredMixin, View):
    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        form = TaskForm(request.POST)
        if form.is_valid():
            task = ProjectService.create_task(
                project=project,
                title=form.cleaned_data['title'],
                assigned_to=form.cleaned_data.get('assigned_to'),
                estimated_hours=form.cleaned_data.get('estimated_hours') or 0,
                due_date=form.cleaned_data.get('due_date'),
                description=form.cleaned_data.get('description', '')
            )
            messages.success(request, f"Task '{task.title}' added.")
        return redirect('projects:project_detail', pk=pk)

class LogTimesheetView(LoginRequiredMixin, View):
    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        form = TimesheetForm(request.POST)
        if form.is_valid():
            ts = ProjectService.log_timesheet(
                task=form.cleaned_data['task'],
                user=request.user,
                hours=form.cleaned_data['hours'],
                description=form.cleaned_data['description'],
                log_date=form.cleaned_data.get('date')
            )
            messages.success(request, f"Logged {ts.hours} hours on task {ts.task.task_code}.")
        return redirect('projects:project_detail', pk=pk)

class UpdateTaskStatusView(LoginRequiredMixin, View):
    def post(self, request, pk, task_id):
        project = get_object_or_404(Project, pk=pk)
        task = get_object_or_404(Task, pk=task_id, project=project)
        new_status = request.POST.get('status')
        if new_status in TaskStatus.values:
            ProjectService.update_task_status(task, new_status)
            messages.success(request, f"Task '{task.title}' moved to {task.get_status_display()}.")
        return redirect('projects:project_detail', pk=pk)
