"""
Nexus ERP - Multi-Currency Foreign Exchange (FX) Mark-to-Market Revaluation Engine
Calculates unrealized FX gains/losses across open foreign-denominated AR/AP balances.
"""

from decimal import Decimal
from apps.organization.models import Company, Currency
from .models import Account, AccountType, AccountSubtype, JournalEntry, EntryType
from .services import DoubleEntryEngine

class CurrencyRevaluationEngine:
    """
    Mark-to-market multi-currency revaluation engine calculating unrealized
    FX foreign exchange variance on balance sheet accounts.
    """

    @classmethod
    def calculate_unrealized_fx_variance(cls, original_amount_foreign: Decimal, booked_exchange_rate: Decimal, current_spot_rate: Decimal, is_asset: bool = True) -> tuple[Decimal, Decimal, str]:
        """
        Calculates unrealized gain or loss on foreign currency denomination.
        Returns: (booked_base_val, current_base_val, gain_or_loss_status)
        """
        booked_val = (original_amount_foreign * booked_exchange_rate).quantize(Decimal('0.01'))
        current_val = (original_amount_foreign * current_spot_rate).quantize(Decimal('0.01'))
        variance = current_val - booked_val

        if is_asset:
            # For Assets (e.g. Foreign AR or Bank): Higher current val is Gain
            status = 'GAIN' if variance > Decimal('0.00') else ('LOSS' if variance < Decimal('0.00') else 'NEUTRAL')
        else:
            # For Liabilities (e.g. Foreign AP): Higher current val is Loss
            status = 'LOSS' if variance > Decimal('0.00') else ('GAIN' if variance < Decimal('0.00') else 'NEUTRAL')

        return booked_val, current_val, status

    @classmethod
    def revalue_foreign_accounts(cls, company: Company, foreign_currency: Currency, current_spot_rate: Decimal) -> dict:
        """
        Scans all accounts denominated in a foreign currency and calculates total unrealized FX delta.
        """
        foreign_accounts = Account.objects.filter(company=company, currency=foreign_currency, is_active=True)
        revaluations = []
        total_fx_adjustment = Decimal('0.00')

        for acct in foreign_accounts:
            booked_rate = foreign_currency.exchange_rate_to_base
            is_asset = (acct.account_type == AccountType.ASSET)
            booked_val, current_val, status = cls.calculate_unrealized_fx_variance(
                acct.net_balance, booked_rate, current_spot_rate, is_asset=is_asset
            )
            delta = current_val - booked_val if is_asset else booked_val - current_val
            total_fx_adjustment += delta

            revaluations.append({
                'account_code': acct.code,
                'account_name': acct.name,
                'foreign_balance': acct.net_balance,
                'booked_rate': booked_rate,
                'current_spot_rate': current_spot_rate,
                'booked_base_value': booked_val,
                'current_base_value': current_val,
                'unrealized_delta': delta,
                'status': status
            })

        return {
            'currency_code': foreign_currency.code,
            'spot_rate': current_spot_rate,
            'total_fx_adjustment': total_fx_adjustment,
            'is_net_gain': (total_fx_adjustment > Decimal('0.00')),
            'account_revaluations': revaluations
        }
