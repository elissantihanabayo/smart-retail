from core.models import AuditLog, Notification
from django.utils import timezone
from decimal import Decimal


def log_action(request_or_user, action, model_name='', object_id='', description='', before=None, after=None, business=None):
    user = None
    req = None
    if hasattr(request_or_user, 'user'):
        req = request_or_user
        user = req.user if getattr(req, 'user', None) and req.user.is_authenticated else None
        business = business or getattr(req, 'business', None)
    else:
        user = request_or_user
        if user and not getattr(user, 'is_authenticated', False):
            user = None
    if business is None and user is not None:
        business = getattr(user, 'business', None)
    if business is None:
        return None
    return AuditLog.objects.create(
        business=business,
        user=user,
        action=action,
        model_name=model_name,
        object_id=str(object_id) if object_id else '',
        description=description or action,
        before_data=before or {},
        after_data=after or {},
    )


def notify(business, title, message, type='system', priority='medium', link=''):
    if not business:
        return None
    return Notification.objects.create(business=business, title=title, message=message, type=type, priority=priority, link=link)


def generate_reference(prefix, business):
    # simple unique reference
    from django.utils.crypto import get_random_string
    return f"{prefix}-{timezone.localdate().strftime('%Y%m%d')}-{get_random_string(5).upper()}"


def money(value):
    return Decimal(value or 0).quantize(Decimal('0.01'))
