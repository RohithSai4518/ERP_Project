from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from apps.core.services import NumberingSequenceService
from .models import SupportTicket, TicketCategory, TicketStatus, TicketPriority, TicketComment
from .forms import SupportTicketForm, TicketCommentForm
from .services import SupportTicketService

class SupportTicketListView(LoginRequiredMixin, ListView):
    model = SupportTicket
    template_name = 'support/ticket_list.html'
    context_object_name = 'tickets'
    paginate_by = 25

    def get_queryset(self):
        qs = SupportTicket.objects.select_related('customer', 'category', 'assigned_to').all().order_by('-created_at')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        priority = self.request.GET.get('priority')
        cat = self.request.GET.get('category')

        if q:
            qs = qs.filter(
                Q(ticket_number__icontains=q) |
                Q(subject__icontains=q) |
                Q(contact_name__icontains=q) |
                Q(contact_email__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        if priority:
            qs = qs.filter(priority=priority)
        if cat:
            qs = qs.filter(category_id=cat)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = TicketCategory.objects.filter(is_active=True)
        ctx['statuses'] = TicketStatus.choices
        ctx['priorities'] = TicketPriority.choices
        ctx['open_count'] = SupportTicket.objects.filter(status=TicketStatus.OPEN).count()
        return ctx

class SupportTicketDetailView(LoginRequiredMixin, DetailView):
    model = SupportTicket
    template_name = 'support/ticket_detail.html'
    context_object_name = 'ticket'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        t = self.object
        ctx['comments'] = t.comments.all()
        ctx['comment_form'] = TicketCommentForm()
        return ctx

class SupportTicketCreateView(LoginRequiredMixin, CreateView):
    model = SupportTicket
    form_class = SupportTicketForm
    template_name = 'support/ticket_form.html'

    def form_valid(self, form):
        ticket = SupportTicketService.create_ticket(form.cleaned_data, user=self.request.user)
        messages.success(self.request, f"Support Ticket '{ticket.ticket_number}' created.")
        return redirect('support:ticket_detail', pk=ticket.pk)

class AddTicketCommentView(LoginRequiredMixin, View):
    def post(self, request, pk):
        ticket = get_object_or_404(SupportTicket, pk=pk)
        form = TicketCommentForm(request.POST, request.FILES)
        if form.is_valid():
            SupportTicketService.add_comment(
                ticket=ticket,
                message=form.cleaned_data['message'],
                author=request.user,
                is_internal=form.cleaned_data.get('is_internal_note', False),
                attachment=form.cleaned_data.get('attachment')
            )
            messages.success(request, "Message posted to ticket.")
        return redirect('support:ticket_detail', pk=pk)

class ResolveTicketView(LoginRequiredMixin, View):
    def post(self, request, pk):
        ticket = get_object_or_404(SupportTicket, pk=pk)
        notes = request.POST.get('resolution_notes', 'Resolved by support team.')
        SupportTicketService.resolve_ticket(ticket, notes, user=request.user)
        messages.success(request, f"Ticket {ticket.ticket_number} marked as resolved.")
        return redirect('support:ticket_detail', pk=pk)
