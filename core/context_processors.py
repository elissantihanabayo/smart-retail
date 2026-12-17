from .models import Business, Notification


def app_context(request):
    biz = getattr(request, 'business', None)
    unread = 0
    if biz and request.user.is_authenticated:
        unread = Notification.objects.filter(business=biz, is_read=False).count()
    return {
        'current_business': biz,
        'unread_notifications_count': unread,
    }
