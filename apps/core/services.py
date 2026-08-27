import csv
import io
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from django.db import transaction
from django.utils import timezone
from django.http import HttpResponse
from .models import SequenceGenerator

class NumberingSequenceService:
    """
    Transaction-safe sequence code generator using row-level locking.
    Prevents race conditions and gaps in financial document numbering.
    """
    
    DEFAULT_CONFIGS = {
        'employee': {'name': 'Employee Code', 'prefix': 'EMP-', 'padding': 4, 'include_year': False},
        'customer': {'name': 'Customer Code', 'prefix': 'CUST-', 'padding': 5, 'include_year': False},
        'supplier': {'name': 'Supplier Code', 'prefix': 'SUP-', 'padding': 5, 'include_year': False},
        'lead': {'name': 'Lead Code', 'prefix': 'LEAD-', 'padding': 5, 'include_year': True},
        'opportunity': {'name': 'Opportunity Code', 'prefix': 'OPP-', 'padding': 5, 'include_year': True},
        'product': {'name': 'Product SKU', 'prefix': 'PRD-', 'padding': 5, 'include_year': False},
        'quotation': {'name': 'Quotation Number', 'prefix': 'QUO-', 'padding': 5, 'include_year': True},
        'sales_order': {'name': 'Sales Order Number', 'prefix': 'SO-', 'padding': 5, 'include_year': True},
        'sales_invoice': {'name': 'Customer Invoice Number', 'prefix': 'INV-', 'padding': 5, 'include_year': True},
        'customer_payment': {'name': 'Customer Payment Receipt', 'prefix': 'RCPT-', 'padding': 5, 'include_year': True},
        'purchase_requisition': {'name': 'Purchase Requisition', 'prefix': 'PR-', 'padding': 5, 'include_year': True},
        'purchase_order': {'name': 'Purchase Order Number', 'prefix': 'PO-', 'padding': 5, 'include_year': True},
        'goods_receipt': {'name': 'Goods Receipt Note', 'prefix': 'GRN-', 'padding': 5, 'include_year': True},
        'supplier_bill': {'name': 'Supplier Invoice / Bill', 'prefix': 'BILL-', 'padding': 5, 'include_year': True},
        'supplier_payment': {'name': 'Supplier Payment Voucher', 'prefix': 'SPV-', 'padding': 5, 'include_year': True},
        'journal_entry': {'name': 'Journal Entry Number', 'prefix': 'JV-', 'padding': 5, 'include_year': True},
        'payslip': {'name': 'Payslip Number', 'prefix': 'PAY-', 'padding': 5, 'include_year': True},
        'stock_movement': {'name': 'Stock Movement Code', 'prefix': 'MOV-', 'padding': 6, 'include_year': True},
        'stock_transfer': {'name': 'Stock Transfer Code', 'prefix': 'TRF-', 'padding': 5, 'include_year': True},
        'stock_adjustment': {'name': 'Stock Adjustment Code', 'prefix': 'ADJ-', 'padding': 5, 'include_year': True},
        'asset': {'name': 'Asset Tag Code', 'prefix': 'AST-', 'padding': 4, 'include_year': False},
        'expense_claim': {'name': 'Expense Claim Code', 'prefix': 'EXP-', 'padding': 5, 'include_year': True},
        'support_ticket': {'name': 'Support Ticket Number', 'prefix': 'TKT-', 'padding': 5, 'include_year': True},
        'project': {'name': 'Project Code', 'prefix': 'PRJ-', 'padding': 4, 'include_year': False},
        'task': {'name': 'Task Code', 'prefix': 'TSK-', 'padding': 5, 'include_year': False},
    }

    @classmethod
    @transaction.atomic
    def generate_next_code(cls, sequence_code: str, custom_prefix: str = None) -> str:
        """
        Generates the next sequential formatted string code for the specified sequence identifier.
        Safely acquires a row lock to ensure sequential uniqueness under concurrent transactions.
        """
        now = timezone.now()
        current_year = now.year
        current_month = now.month

        # Fetch with row-lock or create sequence if it does not exist
        try:
            seq = SequenceGenerator.objects.select_for_update().get(code=sequence_code)
        except SequenceGenerator.DoesNotExist:
            default_info = cls.DEFAULT_CONFIGS.get(sequence_code, {
                'name': sequence_code.replace('_', ' ').title(),
                'prefix': f"{sequence_code[:3].upper()}-",
                'padding': 5,
                'include_year': True,
            })
            seq = SequenceGenerator.objects.create(
                code=sequence_code,
                name=default_info['name'],
                prefix=default_info.get('prefix', ''),
                padding=default_info.get('padding', 5),
                include_year=default_info.get('include_year', True),
                last_year=current_year,
                last_month=current_month,
                next_number=1,
            )
            # Re-lock
            seq = SequenceGenerator.objects.select_for_update().get(id=seq.id)

        # Check for sequence reset
        if seq.reset_frequency == SequenceGenerator.RESET_YEARLY and seq.last_year != current_year:
            seq.next_number = 1
            seq.last_year = current_year
            seq.last_month = current_month
        elif seq.reset_frequency == SequenceGenerator.RESET_MONTHLY and (seq.last_year != current_year or seq.last_month != current_month):
            seq.next_number = 1
            seq.last_year = current_year
            seq.last_month = current_month

        num = seq.next_number
        seq.next_number += seq.step
        seq.save(update_fields=['next_number', 'last_year', 'last_month', 'updated_at'])

        # Format number with zero padding
        num_str = str(num).zfill(seq.padding)

        # Assemble parts
        parts = []
        prefix = custom_prefix if custom_prefix is not None else seq.prefix
        if prefix:
            parts.append(prefix.rstrip('-'))

        if seq.include_year:
            parts.append(str(current_year))

        if seq.include_month:
            parts.append(f"{current_month:02d}")

        formatted_prefix = "-".join(parts)
        if formatted_prefix:
            code_result = f"{formatted_prefix}-{num_str}"
        else:
            code_result = num_str

        if seq.suffix:
            code_result = f"{code_result}{seq.suffix}"

        return code_result

    get_next_sequence_code = generate_next_code

class CurrencyService:
    """Handles financial formatting, rounding, and multi-currency operations."""
    
    @staticmethod
    def round_currency(amount: Decimal | float | int, decimals: int = 2) -> Decimal:
        """Rounds an amount to financial precision using standard banking round-half-up."""
        if amount is None:
            return Decimal('0.00')
        if not isinstance(amount, Decimal):
            amount = Decimal(str(amount))
        exponent = Decimal('1.' + '0' * decimals) if decimals > 0 else Decimal('1')
        return amount.quantize(exponent, rounding=ROUND_HALF_UP)

    @staticmethod
    def format_amount(amount: Decimal | float | int, currency: str = 'USD', symbol: str = '$') -> str:
        """Formats decimal amount as standard currency string."""
        rounded = CurrencyService.round_currency(amount)
        return f"{symbol}{rounded:,.2f}"

class ExportService:
    """Reusable export engine generating CSV and structured downloads."""

    @staticmethod
    def export_to_csv(queryset, fields: list[str], headers: list[str], filename: str = "export.csv") -> HttpResponse:
        """Generates a downloadable HTTP CSV response from a queryset."""
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)
        writer.writerow(headers)

        for obj in queryset:
            row = []
            for field in fields:
                val = obj
                # Support nested attribute lookups (e.g. 'customer.name')
                for part in field.split('__'):
                    if val is None:
                        break
                    if hasattr(val, part):
                        attr = getattr(val, part)
                        val = attr() if callable(attr) else attr
                    elif isinstance(val, dict):
                        val = val.get(part)
                    else:
                        val = None
                
                if isinstance(val, datetime):
                    val = val.strftime('%Y-%m-%d %H:%M:%S')
                elif isinstance(val, Decimal):
                    val = f"{val:.2f}"
                elif val is None:
                    val = ''
                row.append(str(val))
            writer.writerow(row)

        return response
