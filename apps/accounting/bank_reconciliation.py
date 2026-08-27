"""
Nexus ERP - Automated Bank Reconciliation Engine
Imports bank statements, executes rule-based matching against general ledger transactions,
and flags reconciliation variances and discrepancies.
"""

from decimal import Decimal
from typing import NamedTuple
from apps.organization.models import Company
from .models import Account, BankAccount, JournalEntryLine

class BankStatementLine(NamedTuple):
    transaction_date: str
    reference_id: str
    description: str
    amount: Decimal  # Positive for deposit, negative for withdrawal
    bank_balance: Decimal

class BankReconciliationEngine:
    """
    Automated bank reconciliation engine matching bank clearing records
    against posted journal entry lines.
    """

    @classmethod
    def match_statement_lines(cls, bank_account: BankAccount, statement_lines: list[BankStatementLine]) -> dict:
        """
        Matches incoming bank statement lines with unsettled ledger transactions.
        """
        gl_lines = JournalEntryLine.objects.filter(
            account=bank_account.ledger_account,
            journal_entry__is_posted=True
        ).select_related('journal_entry')

        matched = []
        unmatched_bank = []
        matched_gl_ids = set()

        for s_line in statement_lines:
            found_match = False
            # Try matching by exact amount and reference
            for gl in gl_lines:
                if gl.id in matched_gl_ids:
                    continue

                # Net GL amount (Debit is positive cash, Credit is negative cash)
                gl_net = gl.debit_amount - gl.credit_amount

                if gl_net == s_line.amount:
                    # Check reference similarity or date proximity
                    if s_line.reference_id in (gl.journal_entry.reference_document or '') or not s_line.reference_id:
                        matched.append({
                            'statement_line': s_line,
                            'gl_entry': {
                                'id': gl.id,
                                'entry_number': gl.journal_entry.entry_number,
                                'date': gl.journal_entry.entry_date,
                                'amount': gl_net,
                                'description': gl.description
                            },
                            'confidence': 'HIGH_EXACT'
                        })
                        matched_gl_ids.add(gl.id)
                        found_match = True
                        break

            if not found_match:
                unmatched_bank.append({
                    'statement_line': s_line,
                    'possible_reason': 'Unrecorded bank fee, direct deposit, or timing variance'
                })

        # Unmatched GL lines (Outstanding checks or deposits in transit)
        unmatched_gl = []
        for gl in gl_lines:
            if gl.id not in matched_gl_ids:
                unmatched_gl.append({
                    'id': gl.id,
                    'entry_number': gl.journal_entry.entry_number,
                    'date': gl.journal_entry.entry_date,
                    'amount': gl.debit_amount - gl.credit_amount,
                    'description': gl.description,
                    'type': 'Deposit in Transit' if gl.debit_amount > 0 else 'Outstanding Check'
                })

        # Calculate Ending Reconciliation Discrepancy
        statement_ending_balance = statement_lines[-1].bank_balance if statement_lines else bank_account.current_balance
        gl_ending_balance = bank_account.ledger_account.net_balance
        variance = statement_ending_balance - gl_ending_balance

        return {
            'bank_account': bank_account.account_number,
            'statement_ending_balance': statement_ending_balance,
            'gl_ending_balance': gl_ending_balance,
            'reconciliation_variance': variance,
            'is_fully_reconciled': (variance == Decimal('0.00')),
            'matched_count': len(matched),
            'unmatched_bank_count': len(unmatched_bank),
            'unmatched_gl_count': len(unmatched_gl),
            'matched_transactions': matched,
            'unmatched_bank_items': unmatched_bank,
            'unmatched_ledger_items': unmatched_gl,
        }
