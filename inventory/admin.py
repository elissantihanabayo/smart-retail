from django.contrib import admin
from .models import StockMovement, StockAdjustment
admin.site.register(StockMovement)
admin.site.register(StockAdjustment)
