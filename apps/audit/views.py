from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from .models import AuditLog, AuditAction

class AuditLogListView(LoginRequiredMixin, ListView):
    model = AuditLog
    template_name = 'audit/audit_log_list.html'
    context_object_name = 'audit_logs'
    paginate_by = 50

    def get_queryset(self):
        qs = AuditLog.objects.select_related('user').all().order_by('-timestamp')
        
        q = self.request.GET.get('q')
        action = self.request.GET.get('action')
        module = self.request.GET.get('module')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')

        if q:
            qs = qs.filter(
                Q(actor_name__icontains=q) |
                Q(object_repr__icontains=q) |
                Q(description__icontains=q) |
                Q(model_name__icontains=q) |
                Q(ip_address__icontains=q)
            )
        if action:
            qs = qs.filter(action=action)
        if module:
            qs = qs.filter(module=module)
        if date_from:
            qs = qs.filter(timestamp__date__gte=date_from)
        if date_to:
            qs = qs.filter(timestamp__date__lte=date_to)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['actions'] = AuditAction.choices
        ctx['modules'] = AuditLog.objects.values_list('module', flat=True).distinct()
        return ctx

class AuditLogDetailView(LoginRequiredMixin, DetailView):
    model = AuditLog
    template_name = 'audit/audit_log_detail.html'
    context_object_name = 'log'
