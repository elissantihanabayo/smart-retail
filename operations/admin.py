from django.contrib import admin
from .models import Purchase, PurchaseItem, PurchasePayment, Sale, SaleItem, SalePayment, SaleReturn
admin.site.register(Purchase)
admin.site.register(PurchaseItem)
admin.site.register(PurchasePayment)
admin.site.register(Sale)
admin.site.register(SaleItem)
admin.site.register(SalePayment)
admin.site.register(SaleReturn)
