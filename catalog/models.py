from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class Category(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('business', 'name')
        ordering = ['name']

    def __str__(self):
        return self.name


class Supplier(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='suppliers')
    name = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def total_purchases(self):
        from operations.models import Purchase
        return Purchase.objects.filter(supplier=self, status='received').aggregate(total=models.Sum('total_amount'))['total'] or Decimal('0')

    @property
    def total_paid(self):
        from operations.models import PurchasePayment
        return PurchasePayment.objects.filter(supplier=self).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')

    @property
    def outstanding_balance(self):
        bal = Decimal(self.total_purchases) - Decimal(self.total_paid)
        return bal


class Customer(models.Model):
    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='customers')
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_walk_in = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def total_purchases_amount(self):
        from operations.models import Sale
        return Sale.objects.filter(customer=self, status='completed').aggregate(total=models.Sum('total_amount'))['total'] or Decimal('0')

    @property
    def total_paid(self):
        from operations.models import SalePayment
        return SalePayment.objects.filter(customer=self).aggregate(total=models.Sum('amount'))['total'] or Decimal('0')

    @property
    def outstanding_balance(self):
        return Decimal(self.total_purchases_amount) - Decimal(self.total_paid)


class Product(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        INACTIVE = 'inactive', 'Inactive'
        ARCHIVED = 'archived', 'Archived'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='products')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=100)
    barcode = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # per smallest unit
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)   # per smallest unit
    unit_name = models.CharField(max_length=50, default='piece')  # smallest unit name
    pack_name = models.CharField(max_length=50, default='box')
    units_per_pack = models.PositiveIntegerField(default=1)
    minimum_stock = models.PositiveIntegerField(default=0)  # in smallest units
    stock_quantity = models.IntegerField(default=0)  # smallest units
    average_cost = models.DecimalField(max_digits=12, decimal_places=4, default=0)  # weighted avg per smallest unit
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('business', 'sku')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.sku})"

    @property
    def stock_value(self):
        cost = Decimal(self.average_cost or self.purchase_price or 0)
        return Decimal(self.stock_quantity or 0) * cost

    @property
    def is_low_stock(self):
        return self.stock_quantity > 0 and self.stock_quantity <= self.minimum_stock

    @property
    def is_out_of_stock(self):
        return self.stock_quantity <= 0

    def stock_display(self):
        qty = int(self.stock_quantity or 0)
        upp = int(self.units_per_pack or 1)
        if upp > 1:
            packs = abs(qty) // upp
            pieces = abs(qty) % upp
            sign = '-' if qty < 0 else ''
            parts = []
            if packs:
                parts.append(f"{packs} {self.pack_name}{'s' if packs != 1 else ''}")
            if pieces or not parts:
                parts.append(f"{pieces} {self.unit_name}{'s' if pieces != 1 else ''}")
            return sign + ' and '.join(parts)
        unit = self.unit_name or 'unit'
        return f"{qty} {unit}{'s' if abs(qty) != 1 else ''}"

    def to_base_units(self, packs=0, pieces=0):
        return int(packs or 0) * int(self.units_per_pack or 1) + int(pieces or 0)

    @property
    def profit_margin_per_unit(self):
        cost = Decimal(self.average_cost or self.purchase_price or 0)
        price = Decimal(self.selling_price or 0)
        if price <= 0:
            return Decimal('0')
        return ((price - cost) / price) * Decimal('100')
