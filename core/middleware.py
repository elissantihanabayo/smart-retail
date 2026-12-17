from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
from .models import Business


class BusinessMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request.business = None
        if request.user.is_authenticated:
            biz = getattr(request.user, 'business', None)
            if biz:
                request.business = biz
            else:
                # superuser without business: attach first business if exists
                b = Business.objects.first()
                request.business = b
