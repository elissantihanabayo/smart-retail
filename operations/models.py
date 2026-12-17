from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class Purchase(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ORDERED = 'ordered', 'Ordered'
        RECEIVED = 'received', 'Received'
        PARTIALLY_RECEIVED = 'partially_received', 'Partially Received'
        CANCELLED = 'cancelled', 'Cancelled'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='purchases')
    supplier = models.ForeignKey('catalog.Supplier', on_delete=models.PROTECT, related_name='purchases')
    reference = models.CharField(max_length=50)
    purchase_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.DRAFT)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    additional_costs = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_purchases')
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_purchases')
    received_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-purchase_date', '-id']

    def __str__(self):
        return self.reference

    @property
    def balance(self):
        return Decimal(self.total_amount) - Decimal(self.amount_paid)

    def recalc_totals(self):
        subtotal = sum((item.line_total for item in self.items.all()), Decimal('0'))
        self.subtotal = subtotal
        self.total_amount = subtotal - Decimal(self.discount_amount) + Decimal(self.additional_costs)
        paid = self.payments.aggregate(t=models.Sum('amount'))['t'] or Decimal('0')
        self.amount_paid = paid
        self.save(update_fields=['subtotal', 'total_amount', 'amount_paid'])


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity_packs = models.PositiveIntegerField(default=0)
    quantity_pieces = models.PositiveIntegerField(default=0)
    quantity_total = models.PositiveIntegerField(default=0)  # smallest units
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # per smallest unit
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    received_quantity = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        self.quantity_total = int(self.quantity_packs) * int(self.product.units_per_pack or 1) + int(self.quantity_pieces)
        self.line_total = Decimal(self.quantity_total) * Decimal(self.unit_cost)
        super().save(*args, **kwargs)


class PurchasePayment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        MOBILE_MONEY = 'mobile_money', 'Mobile Money'
        BANK = 'bank', 'Bank Transfer'
        CARD = 'card', 'Card'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='purchase_payments')
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='payments')
    supplier = models.ForeignKey('catalog.Supplier', on_delete=models.CASCADE, related_name='purchase_payments')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_date = models.DateField(default=timezone.localdate)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Sale(models.Model):
    class Status(models.TextChoices):
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
        RETURNED = 'returned', 'Returned'
        PARTIAL_RETURN = 'partial_return', 'Partially Returned'

    class PaymentStatus(models.TextChoices):
        PAID = 'paid', 'Paid'
        PARTIAL = 'partial', 'Partial'
        UNPAID = 'unpaid', 'Unpaid'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='sales')
    customer = models.ForeignKey('catalog.Customer', on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    reference = models.CharField(max_length=50)
    sale_date = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PAID)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    cost_of_goods = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gross_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='sales_created')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sale_date', '-id']

    def __str__(self):
        return self.reference

    @property
    def balance(self):
        return Decimal(self.total_amount) - Decimal(self.amount_paid)

    def recalc_totals(self):
        subtotal = sum((item.line_total for item in self.items.all()), Decimal('0'))
        cogs = sum((item.cost_total for item in self.items.all()), Decimal('0'))
        self.subtotal = subtotal
        total = subtotal - Decimal(self.discount_amount) + Decimal(self.tax_amount)
        self.total_amount = total
        self.cost_of_goods = cogs
        self.gross_profit = total - cogs
        paid = self.payments.aggregate(t=models.Sum('amount'))['t'] or Decimal('0')
        self.amount_paid = paid
        if paid <= 0:
            self.payment_status = self.PaymentStatus.UNPAID
        elif paid < total:
            self.payment_status = self.PaymentStatus.PARTIAL
        else:
            self.payment_status = self.PaymentStatus.PAID
        self.save()


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity_packs = models.PositiveIntegerField(default=0)
    quantity_pieces = models.PositiveIntegerField(default=0)
    quantity_total = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # per smallest unit
    unit_cost = models.DecimalField(max_digits=12, decimal_places=4, default=0)   # snapshot COGS per smallest unit
    line_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    cost_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        self.quantity_total = int(self.quantity_packs) * int(self.product.units_per_pack or 1) + int(self.quantity_pieces)
        self.line_total = Decimal(self.quantity_total) * Decimal(self.unit_price)
        self.cost_total = Decimal(self.quantity_total) * Decimal(self.unit_cost)
        super().save(*args, **kwargs)


class SalePayment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        MOBILE_MONEY = 'mobile_money', 'Mobile Money'
        BANK = 'bank', 'Bank Transfer'
        CARD = 'card', 'Card'
        CREDIT = 'credit', 'Credit/Deferred'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='sale_payments')
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='payments')
    customer = models.ForeignKey('catalog.Customer', on_delete=models.SET_NULL, null=True, blank=True, related_name='sale_payments')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_date = models.DateTimeField(default=timezone.now)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.CASH)
    reference = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class SaleReturn(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='sale_returns')
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='returns')
    reason = models.TextField(blank=True)
    refund_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
