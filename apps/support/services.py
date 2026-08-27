from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from apps.core.services import NumberingSequenceService
from apps.notifications.services import NotificationService
from .models import SupportTicket, TicketCategory, TicketStatus, TicketPriority, TicketComment

class SupportTicketService:
    """
    Business logic for customer service ticket lifecycle, SLA deadline tracking, and threaded comments.
    """

    @classmethod
    @transaction.atomic
    def create_ticket(cls, data: dict, customer=None, user=None) -> SupportTicket:
        """
        Creates a new support ticket and sets SLA deadline based on category and priority.
        """
        if not data.get('ticket_number'):
            data['ticket_number'] = NumberingSequenceService.generate_next_code('support_ticket', custom_prefix='TKT-')

        category = data['category']
        priority = data.get('priority', TicketPriority.MEDIUM)

        # Calculate SLA target
        sla_hours = category.default_sla_hours
        if priority == TicketPriority.URGENT:
            sla_hours = max(2, sla_hours // 4)
        elif priority == TicketPriority.HIGH:
            sla_hours = max(4, sla_hours // 2)

        sla_due = timezone.now() + timedelta(hours=sla_hours)
        data['sla_due_at'] = sla_due
        data['customer'] = customer
        data['status'] = TicketStatus.OPEN

        ticket = SupportTicket.objects.create(**data)

        if ticket.assigned_to:
            NotificationService.send_notification(
                recipient=ticket.assigned_to,
                title="New Support Ticket Assigned",
                message=f"Support ticket '{ticket.subject}' ({ticket.ticket_number}) assigned to you.",
                category='task',
                link_url=f"/support/{ticket.pk}/"
            )

        return ticket

    @classmethod
    @transaction.atomic
    def add_comment(cls, ticket: SupportTicket, message: str, author=None, is_internal: bool = False, attachment=None) -> TicketComment:
        """
        Adds a message to the ticket conversation thread and updates status.
        """
        author_name = 'Support Agent'
        if author:
            author_name = author.get_full_name() or author.username

        comment = TicketComment.objects.create(
            ticket=ticket,
            author=author,
            author_name=author_name,
            message=message,
            attachment=attachment,
            is_internal_note=is_internal
        )

        if not is_internal and ticket.status == TicketStatus.WAITING_CUSTOMER:
            ticket.status = TicketStatus.IN_PROGRESS
            ticket.save(update_fields=['status', 'updated_at'])

        return comment

    @classmethod
    @transaction.atomic
    def resolve_ticket(cls, ticket: SupportTicket, resolution_notes: str, user=None) -> SupportTicket:
        """
        Resolves the ticket and records closure timestamp.
        """
        ticket.status = TicketStatus.RESOLVED
        ticket.resolved_at = timezone.now()
        ticket.resolution_notes = resolution_notes
        ticket.save(update_fields=['status', 'resolved_at', 'resolution_notes', 'updated_at'])

        # Add closing comment
        cls.add_comment(
            ticket=ticket,
            message=f"Ticket marked as resolved. Resolution: {resolution_notes}",
            author=user,
            is_internal=False
        )

        return ticket
