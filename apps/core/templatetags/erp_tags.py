from decimal import Decimal
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter(name='currency')
def currency_filter(value, symbol='$'):
    """Formats numeric or decimal value as formatted currency string."""
    if value is None or value == '':
        return f"{symbol}0.00"
    try:
        val = Decimal(str(value))
        return f"{symbol}{val:,.2f}"
    except (ValueError, TypeError):
        return f"{symbol}0.00"

@register.filter(name='percentage')
def percentage_filter(value, decimals=1):
    """Formats numeric value as percentage."""
    if value is None or value == '':
        return "0.0%"
    try:
        val = float(value)
        return f"{val:.{decimals}f}%"
    except (ValueError, TypeError):
        return "0.0%"

@register.filter(name='status_badge')
def status_badge_filter(status):
    """Renders a semantic color-coded status badge HTML tag."""
    if not status:
        return ""
    
    st = str(status).lower().replace(' ', '_').replace('-', '_')
    
    color_map = {
        # Success / Positive
        'active': 'success',
        'approved': 'success',
        'paid': 'success',
        'completed': 'success',
        'delivered': 'success',
        'confirmed': 'success',
        'received': 'success',
        'resolved': 'success',
        'closed': 'success',
        'won': 'success',
        'present': 'success',
        'in_stock': 'success',

        # Warning / Pending / In-progress
        'pending': 'warning',
        'pending_approval': 'warning',
        'draft': 'secondary',
        'in_progress': 'info',
        'sent': 'info',
        'partially_paid': 'warning',
        'partially_received': 'warning',
        'partially_delivered': 'warning',
        'under_review': 'warning',
        'on_leave': 'warning',
        'low_stock': 'warning',
        'late': 'warning',

        # Danger / Negative / Failed
        'inactive': 'danger',
        'rejected': 'danger',
        'cancelled': 'danger',
        'canceled': 'danger',
        'overdue': 'danger',
        'out_of_stock': 'danger',
        'lost': 'danger',
        'absent': 'danger',
        'disposed': 'danger',
        'breached': 'danger',
        'unpaid': 'danger',
        'void': 'danger',
    }

    badge_class = color_map.get(st, 'secondary')
    display_text = str(status).replace('_', ' ').title()
    
    return mark_safe(f'<span class="badge badge-{badge_class}">{display_text}</span>')

@register.filter(name='priority_badge')
def priority_badge_filter(priority):
    """Renders a priority badge with visual weight."""
    if not priority:
        return ""
    p = str(priority).lower()
    
    badge_classes = {
        'urgent': 'badge-danger',
        'critical': 'badge-danger',
        'high': 'badge-warning',
        'medium': 'badge-info',
        'normal': 'badge-info',
        'low': 'badge-light',
    }
    
    badge_cls = badge_classes.get(p, 'badge-light')
    display_text = str(priority).title()
    return mark_safe(f'<span class="badge {badge_cls}">{display_text}</span>')

@register.filter(name='get_item')
def get_item(dictionary, key):
    """Template filter to look up dictionary keys dynamically."""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None

@register.filter(name='math_subtract')
def math_subtract(value, arg):
    """Subtracts argument from value."""
    try:
        return Decimal(str(value)) - Decimal(str(arg))
    except Exception:
        return 0

@register.filter(name='math_multiply')
def math_multiply(value, arg):
    """Multiplies value by argument."""
    try:
        return Decimal(str(value)) * Decimal(str(arg))
    except Exception:
        return 0

@register.filter(name='math_divide')
def math_divide(value, arg):
    """Divides value by argument safely."""
    try:
        d_arg = Decimal(str(arg))
        if d_arg == 0:
            return 0
        return Decimal(str(value)) / d_arg
    except Exception:
        return 0

@register.simple_tag(takes_context=True)
def active_nav(context, pattern, exact=False):
    """Returns 'active' CSS class if current request path matches given URL prefix/pattern."""
    request = context.get('request')
    if not request or not request.path:
        return ''
    
    path = request.path
    if exact:
        return 'active' if path == pattern else ''
    return 'active' if path.startswith(pattern) else ''
