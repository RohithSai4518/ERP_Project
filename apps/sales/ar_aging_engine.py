"""
Nexus ERP - Accounts Receivable Aging & Collections Management Engine
Computes AR aging buckets (Current, 1-30, 31-60, 61-90, 90+ days),
Days Sales Outstanding (DSO), collection probability scoring,
and generates prioritized collector action queues.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum
import datetime

ZERO = Decimal('0.00')
TWO = Decimal('0.01')


class CollectionRisk(str, Enum):
    LOW = 'LOW'         # Current or < 30 days, good payment history
    MEDIUM = 'MEDIUM'   # 31-60 days, some delay history
    HIGH = 'HIGH'       # 61-90 days, persistent overdue
    CRITICAL = 'CRITICAL'  # 90+ days, escalate to collections agency


class InvoiceStatus(str, Enum):
    DRAFT = 'draft'
    SENT = 'sent'
    PARTIALLY_PAID = 'partially_paid'
    OVERDUE = 'overdue'
    PAID = 'paid'
    DISPUTED = 'disputed'
    WRITTEN_OFF = 'written_off'


@dataclass
class AgingInvoice:
    """Single invoice record for aging computation."""
    invoice_number: str
    customer_code: str
    customer_name: str
    invoice_date: datetime.date
    due_date: datetime.date
    total_amount: Decimal
    paid_amount: Decimal
    status: InvoiceStatus
    currency_code: str = 'USD'
    is_disputed: bool = False

    @property
    def balance_due(self) -> Decimal:
        return max(self.total_amount - self.paid_amount, ZERO)

    def days_overdue(self, as_of_date: datetime.date) -> int:
        if as_of_date <= self.due_date:
            return 0
        return (as_of_date - self.due_date).days


@dataclass
class AgingBucket:
    """Aggregated aging bucket for a customer or portfolio."""
    bucket_label: str         # e.g. "Current", "1-30 Days", "31-60 Days"
    from_days: int
    to_days: int              # -1 = open-ended (90+ bucket)
    invoice_count: int = 0
    total_balance: Decimal = ZERO
    disputed_balance: Decimal = ZERO


@dataclass
class CustomerARProfile:
    """Full AR aging and collection profile for a single customer."""
    customer_code: str
    customer_name: str
    total_outstanding: Decimal
    current_bucket: AgingBucket
    bucket_1_30: AgingBucket
    bucket_31_60: AgingBucket
    bucket_61_90: AgingBucket
    bucket_90_plus: AgingBucket
    dso: Decimal
    collection_risk: CollectionRisk
    recommended_action: str
    invoices: List[AgingInvoice] = field(default_factory=list)


@dataclass
class PortfolioAgingReport:
    """Enterprise-wide AR portfolio aging summary."""
    as_of_date: datetime.date
    total_ar_balance: Decimal
    current_balance: Decimal
    overdue_1_30: Decimal
    overdue_31_60: Decimal
    overdue_61_90: Decimal
    overdue_90_plus: Decimal
    total_disputed: Decimal
    portfolio_dso: Decimal
    customer_profiles: List[CustomerARProfile] = field(default_factory=list)
    critical_accounts: List[str] = field(default_factory=list)


class ARAgingEngine:
    """
    Accounts Receivable Aging & DSO Computation Engine.

    Implements standard AR aging methodology per GAAP/credit management best practices:
    - Current: Not yet due
    - 1-30 Days: Mildly overdue — standard dunning letter
    - 31-60 Days: Moderate — escalation call required
    - 61-90 Days: Serious — final notice, hold on new credit
    - 90+ Days: Critical — refer to collections, provisioning for bad debt

    DSO = (AR Balance / Revenue) × Number of Days in Period
    """

    AGING_BUCKETS = [
        ('Current',     0,   0),
        ('1-30 Days',   1,  30),
        ('31-60 Days', 31,  60),
        ('61-90 Days', 61,  90),
        ('90+ Days',   91,  -1),
    ]

    @staticmethod
    def _create_empty_bucket(label: str, from_d: int, to_d: int) -> AgingBucket:
        return AgingBucket(bucket_label=label, from_days=from_d, to_days=to_d)

    @staticmethod
    def _assign_to_bucket(days_overdue: int) -> str:
        """Map days overdue to bucket label."""
        if days_overdue <= 0:
            return 'Current'
        elif days_overdue <= 30:
            return '1-30 Days'
        elif days_overdue <= 60:
            return '31-60 Days'
        elif days_overdue <= 90:
            return '61-90 Days'
        else:
            return '90+ Days'

    @staticmethod
    def _determine_collection_risk(
        bucket_90_plus_balance: Decimal,
        bucket_61_90_balance: Decimal,
        total_outstanding: Decimal
    ) -> CollectionRisk:
        """Determine collection risk tier based on aging distribution."""
        if total_outstanding == ZERO:
            return CollectionRisk.LOW

        critical_pct = bucket_90_plus_balance / total_outstanding
        high_pct = (bucket_90_plus_balance + bucket_61_90_balance) / total_outstanding

        if critical_pct >= Decimal('0.30'):
            return CollectionRisk.CRITICAL
        elif high_pct >= Decimal('0.40'):
            return CollectionRisk.HIGH
        elif high_pct >= Decimal('0.15'):
            return CollectionRisk.MEDIUM
        else:
            return CollectionRisk.LOW

    @staticmethod
    def _collection_action(risk: CollectionRisk, customer_name: str) -> str:
        actions = {
            CollectionRisk.LOW: f'Standard monthly statement to {customer_name}.',
            CollectionRisk.MEDIUM: f'Automated dunning email and follow-up call to {customer_name} AP department.',
            CollectionRisk.HIGH: f'Final notice issued to {customer_name}. New credit orders on hold pending payment.',
            CollectionRisk.CRITICAL: (
                f'ESCALATE: {customer_name} referred to external collections agency. '
                f'Provision for bad debt. Cease all new order processing.'
            ),
        }
        return actions.get(risk, '')

    @staticmethod
    def compute_customer_ar_profile(
        customer_invoices: List[AgingInvoice],
        as_of_date: datetime.date,
        revenue_period_days: int = 90,
        revenue_for_period: Optional[Decimal] = None
    ) -> Optional[CustomerARProfile]:
        """
        Compute full AR aging profile for a single customer.
        Returns None if no outstanding invoices exist.
        """
        open_invoices = [
            inv for inv in customer_invoices
            if inv.status not in (InvoiceStatus.PAID, InvoiceStatus.WRITTEN_OFF)
               and inv.balance_due > ZERO
        ]

        if not open_invoices:
            return None

        customer_code = open_invoices[0].customer_code
        customer_name = open_invoices[0].customer_name

        # Initialize buckets
        buckets = {
            label: ARAgingEngine._create_empty_bucket(label, fd, td)
            for label, fd, td in ARAgingEngine.AGING_BUCKETS
        }

        total_outstanding = ZERO
        total_disputed = ZERO

        for inv in open_invoices:
            days = inv.days_overdue(as_of_date)
            bucket_key = ARAgingEngine._assign_to_bucket(days)
            bucket = buckets[bucket_key]
            bucket.invoice_count += 1
            bucket.total_balance += inv.balance_due
            if inv.is_disputed:
                bucket.disputed_balance += inv.balance_due
                total_disputed += inv.balance_due
            total_outstanding += inv.balance_due

        # DSO = (AR Balance / Revenue) × Period Days
        if revenue_for_period and revenue_for_period > ZERO:
            dso = (total_outstanding / revenue_for_period * Decimal(str(revenue_period_days))).quantize(TWO, ROUND_HALF_UP)
        else:
            dso = ZERO

        risk = ARAgingEngine._determine_collection_risk(
            buckets['90+ Days'].total_balance,
            buckets['61-90 Days'].total_balance,
            total_outstanding
        )
        action = ARAgingEngine._collection_action(risk, customer_name)

        return CustomerARProfile(
            customer_code=customer_code,
            customer_name=customer_name,
            total_outstanding=total_outstanding.quantize(TWO, ROUND_HALF_UP),
            current_bucket=buckets['Current'],
            bucket_1_30=buckets['1-30 Days'],
            bucket_31_60=buckets['31-60 Days'],
            bucket_61_90=buckets['61-90 Days'],
            bucket_90_plus=buckets['90+ Days'],
            dso=dso,
            collection_risk=risk,
            recommended_action=action,
            invoices=open_invoices
        )

    @staticmethod
    def generate_portfolio_aging_report(
        all_invoices: List[AgingInvoice],
        as_of_date: datetime.date,
        total_revenue_period: Optional[Decimal] = None,
        revenue_period_days: int = 90
    ) -> PortfolioAgingReport:
        """
        Generate enterprise-wide AR portfolio aging report.
        Groups invoices by customer, computes profiles, and aggregates portfolio-level metrics.
        """
        # Group by customer
        by_customer: Dict[str, List[AgingInvoice]] = {}
        for inv in all_invoices:
            if inv.customer_code not in by_customer:
                by_customer[inv.customer_code] = []
            by_customer[inv.customer_code].append(inv)

        profiles = []
        for customer_code, invoices in by_customer.items():
            profile = ARAgingEngine.compute_customer_ar_profile(
                invoices, as_of_date,
                revenue_period_days=revenue_period_days,
                revenue_for_period=total_revenue_period
            )
            if profile:
                profiles.append(profile)

        # Sort by total outstanding descending (largest exposures first)
        profiles.sort(key=lambda p: p.total_outstanding, reverse=True)

        total_ar = sum(p.total_outstanding for p in profiles)
        current_bal = sum(p.current_bucket.total_balance for p in profiles)
        bal_1_30 = sum(p.bucket_1_30.total_balance for p in profiles)
        bal_31_60 = sum(p.bucket_31_60.total_balance for p in profiles)
        bal_61_90 = sum(p.bucket_61_90.total_balance for p in profiles)
        bal_90_plus = sum(p.bucket_90_plus.total_balance for p in profiles)
        total_disputed = sum(p.total_outstanding for p in profiles if p.collection_risk == CollectionRisk.CRITICAL)

        # Portfolio DSO
        portfolio_dso = (
            (total_ar / total_revenue_period * Decimal(str(revenue_period_days))).quantize(TWO, ROUND_HALF_UP)
            if total_revenue_period and total_revenue_period > ZERO else ZERO
        )

        critical = [p.customer_code for p in profiles if p.collection_risk == CollectionRisk.CRITICAL]

        return PortfolioAgingReport(
            as_of_date=as_of_date,
            total_ar_balance=total_ar.quantize(TWO, ROUND_HALF_UP),
            current_balance=current_bal.quantize(TWO, ROUND_HALF_UP),
            overdue_1_30=bal_1_30.quantize(TWO, ROUND_HALF_UP),
            overdue_31_60=bal_31_60.quantize(TWO, ROUND_HALF_UP),
            overdue_61_90=bal_61_90.quantize(TWO, ROUND_HALF_UP),
            overdue_90_plus=bal_90_plus.quantize(TWO, ROUND_HALF_UP),
            total_disputed=total_disputed.quantize(TWO, ROUND_HALF_UP),
            portfolio_dso=portfolio_dso,
            customer_profiles=profiles,
            critical_accounts=critical
        )
