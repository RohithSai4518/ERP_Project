from django.contrib import admin
from .models import Account, JournalEntry, JournalEntryLine, BankAccount, BankTransaction

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'account_type', 'subtype', 'balance_debit', 'balance_credit', 'net_balance', 'is_active')
    list_filter = ('account_type', 'subtype', 'is_active', 'company')
    search_fields = ('code', 'name')

class JournalEntryLineInline(admin.TabularInline):
    model = JournalEntryLine
    extra = 0

@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('entry_number', 'entry_date', 'entry_type', 'total_debit', 'total_credit', 'is_balanced', 'status', 'reference_document')
    list_filter = ('entry_type', 'status', 'entry_date')
    search_fields = ('entry_number', 'reference_document', 'notes')
    inlines = [JournalEntryLineInline]

@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('bank_name', 'account_number', 'ledger_account', 'current_balance', 'currency', 'is_active')
    search_fields = ('bank_name', 'account_number')
