from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum
from apps.employees.models import Employee
from .models import Asset, AssetCategory, AssetStatus, AssetAssignmentHistory, AssetMaintenanceLog, DepreciationSchedule
from .forms import AssetForm, AssetCategoryForm, AssetMaintenanceLogForm
from .services import AssetService

class AssetListView(LoginRequiredMixin, ListView):
    model = Asset
    template_name = 'assets/asset_list.html'
    context_object_name = 'assets'
    paginate_by = 25

    def get_queryset(self):
        qs = Asset.objects.select_related('category', 'assigned_to', 'branch').all().order_by('-purchase_date')
        q = self.request.GET.get('q')
        cat = self.request.GET.get('category')
        status = self.request.GET.get('status')

        if q:
            qs = qs.filter(
                Q(asset_code__icontains=q) |
                Q(name__icontains=q) |
                Q(serial_number__icontains=q) |
                Q(model_number__icontains=q)
            )
        if cat:
            qs = qs.filter(category_id=cat)
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = AssetCategory.objects.all()
        ctx['statuses'] = AssetStatus.choices
        ctx['total_assets'] = Asset.objects.count()
        ctx['total_value'] = Asset.objects.aggregate(total=Sum('current_book_value'))['total'] or 0
        return ctx

class AssetDetailView(LoginRequiredMixin, DetailView):
    model = Asset
    template_name = 'assets/asset_detail.html'
    context_object_name = 'asset'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        a = self.object
        ctx['schedules'] = a.depreciation_schedules.all()
        ctx['assignment_history'] = a.assignment_history.select_related('employee').all()
        ctx['maintenance_logs'] = a.maintenance_logs.all()
        ctx['maintenance_form'] = AssetMaintenanceLogForm()
        ctx['employees'] = Employee.objects.filter(status='active')
        return ctx

class AssetCreateView(LoginRequiredMixin, CreateView):
    model = Asset
    form_class = AssetForm
    template_name = 'assets/asset_form.html'

    def form_valid(self, form):
        asset = AssetService.create_asset(form.cleaned_data)
        messages.success(self.request, f"Asset '{asset.name}' ({asset.asset_code}) registered.")
        return redirect('assets:asset_detail', pk=asset.pk)

class AssetUpdateView(LoginRequiredMixin, UpdateView):
    model = Asset
    form_class = AssetForm
    template_name = 'assets/asset_form.html'

    def form_valid(self, form):
        asset = form.save()
        messages.success(self.request, f"Asset '{asset.name}' updated.")
        return redirect('assets:asset_detail', pk=asset.pk)

class AssignAssetView(LoginRequiredMixin, View):
    def post(self, request, pk):
        asset = get_object_or_404(Asset, pk=pk)
        emp_id = request.POST.get('employee')
        condition = request.POST.get('condition', 'Good')
        employee = get_object_or_404(Employee, pk=emp_id)
        AssetService.assign_asset(asset, employee, condition=condition)
        messages.success(request, f"Asset {asset.asset_code} assigned to {employee.get_full_name()}.")
        return redirect('assets:asset_detail', pk=pk)

class ReturnAssetView(LoginRequiredMixin, View):
    def post(self, request, pk):
        asset = get_object_or_404(Asset, pk=pk)
        condition = request.POST.get('condition', 'Returned in good condition')
        AssetService.return_asset(asset, condition=condition)
        messages.success(request, f"Asset {asset.asset_code} returned to storage.")
        return redirect('assets:asset_detail', pk=pk)

class AddMaintenanceLogView(LoginRequiredMixin, View):
    def post(self, request, pk):
        asset = get_object_or_404(Asset, pk=pk)
        form = AssetMaintenanceLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.asset = asset
            log.save()
            messages.success(request, "Maintenance log recorded.")
        return redirect('assets:asset_detail', pk=pk)
