from django import forms
from .models import Account, JournalEntry, BankAccount, BankTransaction

class AccountForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = ('code', 'name', 'account_type', 'subtype', 'parent', 'is_reconcilable', 'description', 'is_active')
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'account_type': forms.Select(attrs={'class': 'form-select'}),
            'subtype': forms.Select(attrs={'class': 'form-select'}),
            'parent': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'is_reconcilable': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class JournalEntryForm(forms.ModelForm):
    class Meta:
        model = JournalEntry
        fields = ('entry_date', 'entry_type', 'reference_document', 'notes')
        widgets = {
            'entry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'entry_type': forms.Select(attrs={'class': 'form-select'}),
            'reference_document': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. INV-1001, BILL-2001'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ('ledger_account', 'bank_name', 'account_number', 'routing_code', 'currency', 'current_balance', 'is_active')
        widgets = {
            'ledger_account': forms.Select(attrs={'class': 'form-select'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'routing_code': forms.TextInput(attrs={'class': 'form-control'}),
            'currency': forms.Select(attrs={'class': 'form-select'}),
            'current_balance': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
