from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum
from apps.employees.models import Employee
from .models import ExpenseClaim, ExpenseClaimItem, ExpenseCategory, ClaimStatus
from .forms import ExpenseClaimForm, ExpenseClaimItemForm
from .services import ExpenseService

class ExpenseClaimListView(LoginRequiredMixin, ListView):
    model = ExpenseClaim
    template_name = 'expenses/claim_list.html'
    context_object_name = 'claims'
    paginate_by = 25

    def get_queryset(self):
        qs = ExpenseClaim.objects.select_related('employee', 'approver').all().order_by('-claim_date')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(
                Q(claim_code__icontains=q) |
                Q(title__icontains=q) |
                Q(employee__first_name__icontains=q) |
                Q(employee__last_name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['statuses'] = ClaimStatus.choices
        ctx['total_pending_amount'] = ExpenseClaim.objects.filter(status=ClaimStatus.SUBMITTED).aggregate(total=Sum('total_amount'))['total'] or 0
        return ctx

class ExpenseClaimDetailView(LoginRequiredMixin, DetailView):
    model = ExpenseClaim
    template_name = 'expenses/claim_detail.html'
    context_object_name = 'claim'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['items'] = self.object.items.select_related('category').all()
        ctx['item_form'] = ExpenseClaimItemForm()
        return ctx

class MyExpensesView(LoginRequiredMixin, View):
    template_name = 'expenses/my_expenses.html'

    def get(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        claims = []
        form = ExpenseClaimForm()
        if emp:
            claims = ExpenseClaim.objects.filter(employee=emp).order_by('-created_at')
        return render(request, self.template_name, {
            'employee': emp,
            'claims': claims,
            'form': form,
        })

    def post(self, request):
        emp = Employee.objects.filter(user=request.user).first()
        if not emp:
            messages.error(request, "No employee record associated with user.")
            return redirect('expenses:my_expenses')

        form = ExpenseClaimForm(request.POST)
        if form.is_valid():
            claim = ExpenseService.create_claim(
                employee=emp,
                title=form.cleaned_data['title'],
                notes=form.cleaned_data.get('notes', '')
            )
            messages.success(request, f"Draft expense claim '{claim.claim_code}' created. Please add receipt items.")
            return redirect('expenses:claim_detail', pk=claim.pk)

        claims = ExpenseClaim.objects.filter(employee=emp).order_by('-created_at')
        return render(request, self.template_name, {'employee': emp, 'claims': claims, 'form': form})

class AddClaimItemView(LoginRequiredMixin, View):
    def post(self, request, pk):
        claim = get_object_or_404(ExpenseClaim, pk=pk)
        form = ExpenseClaimItemForm(request.POST, request.FILES)
        if form.is_valid():
            ExpenseService.add_claim_item(
                claim=claim,
                category=form.cleaned_data['category'],
                merchant=form.cleaned_data['merchant_name'],
                amount=form.cleaned_data['amount'],
                tax_amount=form.cleaned_data.get('tax_amount') or Decimal('0.00'),
                expense_date=form.cleaned_data['expense_date'],
                receipt=form.cleaned_data.get('receipt_document'),
                description=form.cleaned_data.get('description', '')
            )
            messages.success(request, "Receipt item added to claim.")
        return redirect('expenses:claim_detail', pk=pk)

class SubmitClaimView(LoginRequiredMixin, View):
    def post(self, request, pk):
        claim = get_object_or_404(ExpenseClaim, pk=pk)
        claim.status = ClaimStatus.SUBMITTED
        claim.save(update_fields=['status', 'updated_at'])
        messages.success(request, f"Claim '{claim.claim_code}' submitted for manager review.")
        return redirect('expenses:claim_detail', pk=pk)

class ApproveClaimView(LoginRequiredMixin, View):
    def post(self, request, pk):
        claim = get_object_or_404(ExpenseClaim, pk=pk)
        ExpenseService.approve_claim(claim, request.user)
        messages.success(request, f"Expense claim '{claim.claim_code}' approved.")
        return redirect('expenses:claim_detail', pk=pk)

class ReimburseClaimView(LoginRequiredMixin, View):
    def post(self, request, pk):
        claim = get_object_or_404(ExpenseClaim, pk=pk)
        ref = request.POST.get('reference', '')
        ExpenseService.reimburse_claim(claim, reference=ref)
        messages.success(request, f"Expense claim '{claim.claim_code}' marked as reimbursed.")
        return redirect('expenses:claim_detail', pk=pk)
