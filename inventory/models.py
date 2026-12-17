from django.db import models
from django.conf import settings
from decimal import Decimal


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        IN = 'in', 'Stock In'
        OUT = 'out', 'Stock Out'
        ADJUSTMENT = 'adjustment', 'Adjustment'
        SALE = 'sale', 'Sale'
        PURCHASE = 'purchase', 'Purchase'
        RETURN_IN = 'return_in', 'Return In'
        RETURN_OUT = 'return_out', 'Return Out'
        DAMAGE = 'damage', 'Damage'
        EXPIRED = 'expired', 'Expired'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='stock_movements')
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity = models.IntegerField()  # positive for in, negative for out
    unit_cost = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    reference = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} {self.movement_type} {self.quantity}"


class StockAdjustment(models.Model):
    class Reason(models.TextChoices):
        DAMAGE = 'damage', 'Damage'
        EXPIRED = 'expired', 'Expired'
        LOST = 'lost', 'Lost/Theft'
        COUNT_CORRECTION = 'count_correction', 'Count Correction'
        RETURN = 'return', 'Return'
        OTHER = 'other', 'Other'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='stock_adjustments')
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, related_name='adjustments')
    reason = models.CharField(max_length=30, choices=Reason.choices)
    quantity_change = models.IntegerField()  # can be negative or positive
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
