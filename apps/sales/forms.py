from django import forms
from .models import Quotation, SalesOrder, CustomerInvoice, PaymentReceived

class QuotationForm(forms.ModelForm):
    class Meta:
        model = Quotation
        fields = ('customer', 'quotation_date', 'valid_until_date', 'payment_terms_days', 'terms_and_conditions', 'notes')
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'quotation_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'valid_until_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'payment_terms_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'terms_and_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ('customer', 'warehouse', 'order_date', 'expected_delivery_date', 'shipping_address', 'shipping_carrier', 'notes')
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'warehouse': forms.Select(attrs={'class': 'form-select'}),
            'order_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expected_delivery_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'shipping_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'shipping_carrier': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class CustomerInvoiceForm(forms.ModelForm):
    class Meta:
        model = CustomerInvoice
        fields = ('customer', 'invoice_date', 'due_date', 'payment_terms_days', 'notes')
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'invoice_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'payment_terms_days': forms.NumberInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class PaymentReceivedForm(forms.ModelForm):
    class Meta:
        model = PaymentReceived
        fields = ('amount', 'payment_method', 'transaction_reference', 'notes')
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'transaction_reference': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Wire Ref / Check #'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
