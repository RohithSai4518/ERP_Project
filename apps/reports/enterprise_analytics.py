"""
Enterprise analytics and decision-support services.

This module provides read-only operational intelligence for executive dashboards,
controllers, procurement teams, and warehouse managers. Each report returns plain
Python dictionaries so it can be consumed by Django views, DRF serializers,
background jobs, or scheduled exports without coupling the calculations to a
presentation layer.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, Iterator

from django.db.models import Avg, Count, F, Q, Sum
from django.utils import timezone

from apps.accounting.models import Account, AccountType, BankAccount
from apps.attendance.models import DailyAttendance
from apps.crm.models import Customer, Opportunity, PipelineStage
from apps.employees.models import Employee
from apps.expenses.models import ExpenseClaim
from apps.inventory.models import Product, StockLevel, StockMovement
from apps.payroll.models import Payslip, PayrollPeriod
from apps.procurement.models import PurchaseOrder, PurchaseOrderItem, Supplier, SupplierInvoice
from apps.sales.models import CustomerInvoice, InvoiceStatus, SalesOrder


ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")


@dataclass(frozen=True)
class DateRange:
    """Inclusive date range used by period-based reports."""

    start: date
    end: date

    def contains(self, value: date | None) -> bool:
        return value is not None and self.start <= value <= self.end

    @classmethod
    def current_month(cls) -> "DateRange":
        today = timezone.now().date()
        return cls(today.replace(day=1), today)

    @classmethod
    def previous_month(cls) -> "DateRange":
        current = cls.current_month()
        previous_end = current.start - timedelta(days=1)
        return cls(previous_end.replace(day=1), previous_end)


class DecimalMath:
    """Financial rounding helpers shared by analytics calculations."""

    @staticmethod
    def money(value: Decimal | int | float | None) -> Decimal:
        if value is None:
            return ZERO
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def percent(numerator: Decimal | int | float, denominator: Decimal | int | float) -> Decimal:
        denominator = Decimal(str(denominator))
        if denominator == 0:
            return ZERO
        return (Decimal(str(numerator)) / denominator * HUNDRED).quantize(Decimal("0.01"))


class CashFlowForecastService:
    """Projects near-term cash movement from receivables, payables, and payroll."""

    @classmethod
    def forecast(cls, horizon_days: int = 90, as_of: date | None = None) -> dict:
        as_of = as_of or timezone.now().date()
        horizon_end = as_of + timedelta(days=horizon_days)
        opening_cash = BankAccount.objects.aggregate(total=Sum("current_balance"))["total"] or ZERO
        inflows = cls._receivable_inflows(as_of, horizon_end)
        outflows = cls._payable_outflows(as_of, horizon_end)
        payroll = cls._payroll_outflows(as_of, horizon_end)
        expense_outflows = cls._expense_outflows(as_of, horizon_end)
        total_inflows = sum((item["amount"] for item in inflows), ZERO)
        total_outflows = sum((item["amount"] for item in outflows + payroll + expense_outflows), ZERO)
        return {
            "as_of": as_of,
            "horizon_end": horizon_end,
            "opening_cash": DecimalMath.money(opening_cash),
            "inflows": inflows,
            "outflows": outflows + payroll + expense_outflows,
            "total_inflows": DecimalMath.money(total_inflows),
            "total_outflows": DecimalMath.money(total_outflows),
            "net_change": DecimalMath.money(total_inflows - total_outflows),
            "projected_closing_cash": DecimalMath.money(opening_cash + total_inflows - total_outflows),
        }

    @staticmethod
    def _receivable_inflows(start: date, end: date) -> list[dict]:
        invoices = CustomerInvoice.objects.exclude(status=InvoiceStatus.PAID).select_related("customer")
        buckets = defaultdict(lambda: ZERO)
        for invoice in invoices:
            due_date = invoice.due_date or invoice.invoice_date
            if start <= due_date <= end and invoice.balance_due > 0:
                buckets[due_date] += invoice.balance_due
        return [{"date": day, "source": "receivables", "amount": DecimalMath.money(amount)} for day, amount in sorted(buckets.items())]

    @staticmethod
    def _payable_outflows(start: date, end: date) -> list[dict]:
        bills = SupplierInvoice.objects.exclude(payment_status="paid").select_related("supplier")
        buckets = defaultdict(lambda: ZERO)
        for bill in bills:
            due_date = bill.due_date or bill.invoice_date
            balance = getattr(bill, "outstanding_balance", bill.total_amount)
            if start <= due_date <= end and balance > 0:
                buckets[due_date] += balance
        return [{"date": day, "source": "payables", "amount": DecimalMath.money(amount)} for day, amount in sorted(buckets.items())]

    @staticmethod
    def _payroll_outflows(start: date, end: date) -> list[dict]:
        rows = []
        for period in PayrollPeriod.objects.filter(payment_date__range=(start, end)):
            amount = Payslip.objects.filter(payroll_period=period).aggregate(total=Sum("net_salary"))["total"] or ZERO
            rows.append({"date": period.payment_date, "source": "payroll", "amount": DecimalMath.money(amount)})
        return rows

    @staticmethod
    def _expense_outflows(start: date, end: date) -> list[dict]:
        claims = ExpenseClaim.objects.filter(status__in=["approved", "reimbursed"], claim_date__range=(start, end))
        amount = claims.aggregate(total=Sum("total_amount"))["total"] or ZERO
        if amount == 0:
            return []
        return [{"date": end, "source": "employee_expenses", "amount": DecimalMath.money(amount)}]


class SalesFunnelAnalytics:
    """Measures opportunity volume, weighted pipeline, and stage conversion."""

    @classmethod
    def summarize(cls, as_of: date | None = None) -> dict:
        as_of = as_of or timezone.now().date()
        stages = PipelineStage.objects.filter(is_active=True).order_by("order_sequence")
        opportunities = Opportunity.objects.filter(is_deleted=False).select_related("stage", "customer")
        rows = []
        total_amount = ZERO
        weighted_amount = ZERO
        won_amount = ZERO
        lost_amount = ZERO
        for stage in stages:
            stage_opportunities = [item for item in opportunities if item.stage_id == stage.id]
            amount = sum((item.deal_amount for item in stage_opportunities), ZERO)
            weighted = amount * Decimal(stage.win_probability_percent) / HUNDRED
            rows.append({
                "stage": stage.name,
                "stage_code": stage.code,
                "count": len(stage_opportunities),
                "amount": DecimalMath.money(amount),
                "weighted_amount": DecimalMath.money(weighted),
                "win_probability_percent": stage.win_probability_percent,
            })
            total_amount += amount
            weighted_amount += weighted
            if stage.is_won:
                won_amount += amount
            if stage.is_lost:
                lost_amount += amount
        active_count = opportunities.exclude(stage__is_won=True).exclude(stage__is_lost=True).count()
        return {
            "as_of": as_of,
            "stages": rows,
            "total_pipeline": DecimalMath.money(total_amount),
            "weighted_pipeline": DecimalMath.money(weighted_amount),
            "won_amount": DecimalMath.money(won_amount),
            "lost_amount": DecimalMath.money(lost_amount),
            "active_opportunities": active_count,
            "win_rate": DecimalMath.percent(won_amount, won_amount + lost_amount),
        }

    @classmethod
    def customer_concentration(cls, limit: int = 10) -> list[dict]:
        rows = Customer.objects.annotate(
            opportunity_value=Sum("opportunities__deal_amount", filter=Q(opportunities__is_deleted=False))
        ).filter(opportunity_value__gt=0).order_by("-opportunity_value")[:limit]
        total = sum((row.opportunity_value for row in rows), ZERO)
        return [{"customer": row.name, "amount": DecimalMath.money(row.opportunity_value), "share": DecimalMath.percent(row.opportunity_value, total)} for row in rows]


class InventoryPlanningService:
    """Calculates reorder recommendations and stock health indicators."""

    @classmethod
    def reorder_recommendations(cls, lookback_days: int = 90, service_level: Decimal = Decimal("1.20")) -> list[dict]:
        cutoff = timezone.now().date() - timedelta(days=lookback_days)
        levels = StockLevel.objects.select_related("product", "warehouse")
        results = []
        for level in levels:
            movement_filter = Q(product=level.product, warehouse=level.warehouse, movement_date__gte=cutoff)
            issued = StockMovement.objects.filter(movement_filter, movement_type__in=["issue", "sale", "out"]).aggregate(total=Sum("quantity"))["total"] or ZERO
            daily_usage = issued / Decimal(str(max(lookback_days, 1)))
            reorder_point = daily_usage * Decimal("14") * service_level
            available = level.quantity_on_hand - level.quantity_reserved
            deficit = max(ZERO, reorder_point - available)
            if deficit <= 0:
                continue
            results.append({
                "sku": level.product.sku,
                "product": level.product.name,
                "warehouse": level.warehouse.code,
                "available": available,
                "daily_usage": DecimalMath.money(daily_usage),
                "reorder_point": DecimalMath.money(reorder_point),
                "recommended_quantity": DecimalMath.money(deficit),
                "priority": "critical" if available <= 0 else "high" if available < daily_usage * 7 else "normal",
            })
        return sorted(results, key=lambda item: (item["priority"] != "critical", item["priority"] != "high", item["sku"]))

    @classmethod
    def warehouse_health(cls) -> list[dict]:
        rows = []
        for warehouse_id, warehouse_name in StockLevel.objects.values_list("warehouse_id", "warehouse__name").distinct():
            levels = StockLevel.objects.filter(warehouse_id=warehouse_id)
            total = levels.count()
            low = sum(1 for level in levels if level.quantity_on_hand <= level.quantity_reserved)
            value = sum((level.total_cost for level in levels), ZERO)
            rows.append({"warehouse": warehouse_name, "stock_items": total, "at_risk_items": low, "inventory_value": DecimalMath.money(value), "health_percent": DecimalMath.percent(total - low, total)})
        return rows


class SupplierScorecardService:
    """Ranks suppliers using spend, delivery, invoice variance, and activity."""

    @classmethod
    def build(cls, supplier_id: int | None = None) -> list[dict]:
        suppliers = Supplier.objects.filter(is_active=True)
        if supplier_id:
            suppliers = suppliers.filter(id=supplier_id)
        scorecards = []
        for supplier in suppliers:
            orders = PurchaseOrder.objects.filter(supplier=supplier)
            invoices = SupplierInvoice.objects.filter(supplier=supplier)
            spend = orders.aggregate(total=Sum("total_amount"))["total"] or ZERO
            order_count = orders.count()
            on_time = orders.filter(status__in=["received", "closed"]).count()
            on_time_rate = DecimalMath.percent(on_time, order_count)
            invoice_count = invoices.count()
            paid = invoices.filter(payment_status="paid").count()
            payment_rate = DecimalMath.percent(paid, invoice_count)
            score = DecimalMath.money((on_time_rate * Decimal("0.60")) + (payment_rate * Decimal("0.20")) + min(Decimal("20"), spend / Decimal("100000")))
            scorecards.append({"supplier": supplier.name, "supplier_code": supplier.supplier_code, "spend": DecimalMath.money(spend), "purchase_orders": order_count, "on_time_rate": on_time_rate, "invoice_payment_rate": payment_rate, "score": score, "rating": "excellent" if score >= 90 else "good" if score >= 75 else "watch" if score >= 55 else "critical"})
        return sorted(scorecards, key=lambda row: row["score"], reverse=True)


class WorkforceCostAnalytics:
    """Aggregates payroll and attendance costs for workforce planning."""

    @classmethod
    def summarize(cls, period: PayrollPeriod | None = None) -> dict:
        payslips = Payslip.objects.all()
        if period:
            payslips = payslips.filter(payroll_period=period)
        totals = payslips.aggregate(gross=Sum("gross_salary"), deductions=Sum("total_deductions"), net=Sum("net_salary"))
        employees = Employee.objects.filter(status="active")
        attendance = DailyAttendance.objects.filter(date=timezone.now().date())
        present = attendance.filter(status__in=["present", "late", "half_day"]).count()
        headcount = employees.count()
        by_department = []
        for department_id, department_name in employees.values_list("department_id", "department__name").distinct():
            department_employees = employees.filter(department_id=department_id)
            department_ids = department_employees.values_list("id", flat=True)
            department_pay = payslips.filter(employee_id__in=department_ids).aggregate(total=Sum("gross_salary"))["total"] or ZERO
            by_department.append({"department": department_name, "headcount": department_employees.count(), "gross_pay": DecimalMath.money(department_pay)})
        return {"headcount": headcount, "present_today": present, "attendance_rate": DecimalMath.percent(present, headcount), "gross_pay": DecimalMath.money(totals["gross"]), "deductions": DecimalMath.money(totals["deductions"]), "net_pay": DecimalMath.money(totals["net"]), "by_department": by_department}


class ExecutiveAnalyticsService:
    """Combines the independent analytics into one executive snapshot."""

    @classmethod
    def snapshot(cls) -> dict:
        return {"generated_at": timezone.now(), "cash_flow": CashFlowForecastService.forecast(), "sales_funnel": SalesFunnelAnalytics.summarize(), "inventory": {"reorder_recommendations": InventoryPlanningService.reorder_recommendations(), "warehouse_health": InventoryPlanningService.warehouse_health()}, "suppliers": SupplierScorecardService.build(), "workforce": WorkforceCostAnalytics.summarize()}
