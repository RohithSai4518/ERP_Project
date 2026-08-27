"""
Nexus ERP - Request for Quotation (RFQ) Tender & Supplier Bid Comparison Engine
Evaluates supplier tenders, scores bids based on price, lead time, and vendor rating,
and automatically awards purchase contracts.
"""

from decimal import Decimal
from typing import NamedTuple
from apps.procurement.models import Supplier
from apps.products.models import Product

class SupplierBid(NamedTuple):
    supplier: Supplier
    quoted_unit_price: Decimal
    lead_time_days: int
    payment_terms_days: int

class RFQComparisonEngine:
    """
    Multi-criteria decision analysis (MCDA) engine evaluating competitive supplier quotes.
    """

    # Scoring Weights
    WEIGHT_PRICE = Decimal('0.50')       # 50%
    WEIGHT_LEAD_TIME = Decimal('0.30')   # 30%
    WEIGHT_REPUTATION = Decimal('0.20')  # 20%

    @classmethod
    def evaluate_rfq_bids(cls, product: Product, quantity: Decimal, bids: list[SupplierBid]) -> dict:
        """
        Ranks incoming vendor bids and recommends optimal purchase award.
        """
        if not bids:
            return {'error': 'No bids submitted'}

        # Find min price and min lead time for normalization
        min_price = min(b.quoted_unit_price for b in bids)
        min_lead_time = min(b.lead_time_days for b in bids)

        scored_bids = []

        for b in bids:
            # Price Score (Higher is better: MinPrice / QuotedPrice * 100)
            price_score = ((min_price / b.quoted_unit_price) * Decimal('100.0')).quantize(Decimal('0.01')) if b.quoted_unit_price > 0 else Decimal('100.0')

            # Lead Time Score (Higher is better: MinLeadTime / LeadTime * 100)
            lead_score = ((Decimal(str(min_lead_time)) / Decimal(str(b.lead_time_days))) * Decimal('100.0')).quantize(Decimal('0.01')) if b.lead_time_days > 0 else Decimal('100.0')

            # Reputation Score (Rating out of 5.0 scaled to 100)
            rep_score = (b.supplier.rating_score * Decimal('20.0')).quantize(Decimal('0.01'))

            # Composite Score
            composite_score = (
                (price_score * cls.WEIGHT_PRICE) +
                (lead_score * cls.WEIGHT_LEAD_TIME) +
                (rep_score * cls.WEIGHT_REPUTATION)
            ).quantize(Decimal('0.01'))

            total_contract_value = (b.quoted_unit_price * quantity).quantize(Decimal('0.01'))

            scored_bids.append({
                'supplier_code': b.supplier.supplier_code,
                'supplier_name': b.supplier.name,
                'quoted_unit_price': b.quoted_unit_price,
                'total_contract_value': total_contract_value,
                'lead_time_days': b.lead_time_days,
                'price_score': price_score,
                'lead_time_score': lead_score,
                'reputation_score': rep_score,
                'composite_score': composite_score
            })

        # Sort descending by composite score
        scored_bids.sort(key=lambda x: x['composite_score'], reverse=True)
        recommended_winner = scored_bids[0]

        return {
            'product_sku': product.sku,
            'target_quantity': quantity,
            'total_bids_evaluated': len(bids),
            'recommended_winner': recommended_winner,
            'bid_rankings': scored_bids
        }
