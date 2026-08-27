from django.urls import path
from . import views

app_name = 'accounting'

urlpatterns = [
    # Chart of Accounts
    path('chart-of-accounts/', views.ChartOfAccountsView.as_view(), name='chart_of_accounts'),

    # General Ledger & Journal
    path('journal/', views.JournalEntryListView.as_view(), name='journal_list'),
    path('journal/<int:pk>/', views.JournalEntryDetailView.as_view(), name='journal_detail'),
    path('general-ledger/', views.GeneralLedgerView.as_view(), name='general_ledger'),

    # Financial Statements & Reports
    path('trial-balance/', views.TrialBalanceView.as_view(), name='trial_balance'),
    path('income-statement/', views.IncomeStatementView.as_view(), name='income_statement'),
    path('balance-sheet/', views.BalanceSheetView.as_view(), name='balance_sheet'),

    # Bank Accounts
    path('banks/', views.BankAccountListView.as_view(), name='bank_list'),
]
