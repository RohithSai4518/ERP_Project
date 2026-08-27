"""
Nexus ERP - Business-Hours Service Level Agreement (SLA) Engine
Calculates true business-hours SLA target deadlines (excluding weekends and non-operating hours),
detects SLA breach risks, and triggers automated managerial escalations.
"""

import datetime
from django.utils import timezone
from .models import SupportTicket, TicketPriority

class ServiceLevelAgreementEngine:
    """
    SLA timer calculation engine based on enterprise 8x5 or 24x7 support tiers.
    """

    BUSINESS_START_HOUR = 8   # 8:00 AM
    BUSINESS_END_HOUR = 18    # 6:00 PM
    BUSINESS_HOURS_PER_DAY = 10

    @classmethod
    def calculate_business_hours_deadline(cls, start_dt: datetime.datetime, target_hours: int, is_24x7: bool = False) -> datetime.datetime:
        """
        Calculates resolution deadline by advancing only through active business hours.
        """
        if is_24x7:
            return start_dt + datetime.timedelta(hours=target_hours)

        current = start_dt
        hours_remaining = target_hours

        while hours_remaining > 0:
            # Skip Saturday (5) and Sunday (6)
            if current.weekday() >= 5:
                current = current + datetime.timedelta(days=1)
                current = current.replace(hour=cls.BUSINESS_START_HOUR, minute=0, second=0)
                continue

            # Check if before opening
            if current.hour < cls.BUSINESS_START_HOUR:
                current = current.replace(hour=cls.BUSINESS_START_HOUR, minute=0, second=0)

            # Check if after closing
            if current.hour >= cls.BUSINESS_END_HOUR:
                current = current + datetime.timedelta(days=1)
                current = current.replace(hour=cls.BUSINESS_START_HOUR, minute=0, second=0)
                continue

            # Advance 1 hour
            current += datetime.timedelta(hours=1)
            hours_remaining -= 1

        return current

    @classmethod
    def check_sla_health(cls, ticket: SupportTicket) -> dict:
        """
        Evaluates SLA time remaining and breach urgency.
        """
        if not ticket.sla_due_at:
            return {'status': 'NO_SLA', 'time_left_minutes': None, 'is_breached': False}

        now = timezone.now()
        diff = ticket.sla_due_at - now
        total_minutes = int(diff.total_seconds() / 60)

        is_breached = total_minutes < 0
        if is_breached:
            status = 'BREACHED'
        elif total_minutes <= 60:
            status = 'CRITICAL_RISK'
        elif total_minutes <= 180:
            status = 'WARNING'
        else:
            status = 'HEALTHY'

        return {
            'ticket_number': ticket.ticket_number,
            'sla_due_at': ticket.sla_due_at,
            'time_left_minutes': total_minutes,
            'is_breached': is_breached,
            'sla_health_status': status
        }
