from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class ExpenseCategory(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='expense_categories')
    name = models.CharField(max_length=120)

    class Meta:
        unique_together = ('business', 'name')
        ordering = ['name']

    def __str__(self):
        return self.name


class Expense(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        MOBILE_MONEY = 'mobile_money', 'Mobile Money'
        BANK = 'bank', 'Bank Transfer'
        CARD = 'card', 'Card'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='expenses')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField(default=timezone.localdate)
    payment_method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    receipt = models.FileField(upload_to='expense_receipts/', blank=True, null=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-expense_date', '-id']

    def __str__(self):
        return f"{self.description} - {self.amount}"
