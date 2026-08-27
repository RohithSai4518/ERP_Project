from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from apps.organization.services import OrganizationService
from .models import (
    Account, AccountType, AccountSubtype,
    JournalEntry, JournalEntryLine, JournalEntryStatus, JournalEntryType,
    BankAccount, BankTransaction
)
from .forms import AccountForm, JournalEntryForm, BankAccountForm
from .services import DoubleEntryEngine

class ChartOfAccountsView(LoginRequiredMixin, View):
    template_name = 'accounting/chart_of_accounts.html'

    def get(self, request):
        company = OrganizationService.get_default_company()
        accounts = Account.objects.filter(company=company, is_active=True).order_by('code')
        
        # Group by account type
        assets = accounts.filter(account_type=AccountType.ASSET)
        liabilities = accounts.filter(account_type=AccountType.LIABILITY)
        equity = accounts.filter(account_type=AccountType.EQUITY)
        revenue = accounts.filter(account_type=AccountType.REVENUE)
        expenses = accounts.filter(account_type=AccountType.EXPENSE)

        return render(request, self.template_name, {
            'company': company,
            'assets': assets,
            'liabilities': liabilities,
            'equity': equity,
            'revenue': revenue,
            'expenses': expenses,
            'form': AccountForm(),
        })

    def post(self, request):
        company = OrganizationService.get_default_company()
        form = AccountForm(request.POST)
        if form.is_valid():
            acct = form.save(commit=False)
            acct.company = company
            acct.save()
            messages.success(request, f"Account '{acct.code} - {acct.name}' created.")
        else:
            messages.error(request, "Failed to create account. Please check data.")
        return redirect('accounting:chart_of_accounts')

class JournalEntryListView(LoginRequiredMixin, ListView):
    model = JournalEntry
    template_name = 'accounting/journal_list.html'
    context_object_name = 'journal_entries'
    paginate_by = 30

    def get_queryset(self):
        qs = JournalEntry.objects.select_related('posted_by').all().order_by('-entry_date', '-created_at')
        q = self.request.GET.get('q')
        e_type = self.request.GET.get('type')
        if q:
            qs = qs.filter(
                Q(entry_number__icontains=q) |
                Q(reference_document__icontains=q) |
                Q(notes__icontains=q)
            )
        if e_type:
            qs = qs.filter(entry_type=e_type)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['entry_types'] = JournalEntryType.choices
        return ctx

class JournalEntryDetailView(LoginRequiredMixin, DetailView):
    model = JournalEntry
    template_name = 'accounting/journal_detail.html'
    context_object_name = 'jv'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['lines'] = self.object.lines.select_related('account').all()
        return ctx

class TrialBalanceView(LoginRequiredMixin, View):
    template_name = 'accounting/trial_balance.html'

    def get(self, request):
        company = OrganizationService.get_default_company()
        tb_data = DoubleEntryEngine.get_trial_balance(company)
        return render(request, self.template_name, {
            'company': company,
            'tb': tb_data,
        })

class IncomeStatementView(LoginRequiredMixin, View):
    template_name = 'accounting/income_statement.html'

    def get(self, request):
        company = OrganizationService.get_default_company()
        pnl_data = DoubleEntryEngine.get_income_statement(company)
        return render(request, self.template_name, {
            'company': company,
            'pnl': pnl_data,
        })

class BalanceSheetView(LoginRequiredMixin, View):
    template_name = 'accounting/balance_sheet.html'

    def get(self, request):
        company = OrganizationService.get_default_company()
        bs_data = DoubleEntryEngine.get_balance_sheet(company)
        return render(request, self.template_name, {
            'company': company,
            'bs': bs_data,
        })

class GeneralLedgerView(LoginRequiredMixin, View):
    template_name = 'accounting/general_ledger.html'

    def get(self, request):
        company = OrganizationService.get_default_company()
        account_id = request.GET.get('account')
        account = None
        lines = []

        if account_id:
            account = get_object_or_404(Account, id=account_id, company=company)
            lines = JournalEntryLine.objects.filter(account=account).select_related('journal_entry').order_by('journal_entry__entry_date')

        accounts = Account.objects.filter(company=company, is_active=True).order_by('code')
        return render(request, self.template_name, {
            'company': company,
            'accounts': accounts,
            'selected_account': account,
            'lines': lines,
        })

class BankAccountListView(LoginRequiredMixin, ListView):
    model = BankAccount
    template_name = 'accounting/bank_list.html'
    context_object_name = 'bank_accounts'
