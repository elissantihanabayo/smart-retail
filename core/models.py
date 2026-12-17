from django.db import models
from django.conf import settings


class Business(models.Model):
    name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to='business/', blank=True, null=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    currency = models.CharField(max_length=10, default='RWF')
    timezone = models.CharField(max_length=50, default='Africa/Kigali')
    date_format = models.CharField(max_length=30, default='%Y-%m-%d')
    receipt_header = models.CharField(max_length=255, blank=True, default='Thank you for your business!')
    receipt_footer = models.CharField(max_length=255, blank=True, default='Manage Today. Grow Tomorrow.')
    tax_enabled = models.BooleanField(default=False)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_name = models.CharField(max_length=50, default='VAT')
    low_stock_threshold_default = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class BusinessSetting(models.Model):
    business = models.OneToOneField(Business, on_delete=models.CASCADE, related_name='settings')
    allow_negative_stock = models.BooleanField(default=False)
    receipt_show_logo = models.BooleanField(default=True)
    notification_low_stock = models.BooleanField(default=True)
    notification_out_of_stock = models.BooleanField(default=True)
    notification_unpaid = models.BooleanField(default=True)
    notification_expense_spike = models.BooleanField(default=True)

    def __str__(self):
        return f"Settings - {self.business.name}"


class AuditLog(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='audit_logs')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=50, blank=True)
    description = models.TextField()
    before_data = models.JSONField(default=dict, blank=True)
    after_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} - {self.model_name} #{self.object_id}"


class Notification(models.Model):
    class Types(models.TextChoices):
        LOW_STOCK = 'low_stock', 'Low Stock'
        OUT_OF_STOCK = 'out_of_stock', 'Out of Stock'
        SALE = 'sale', 'Sale'
        PURCHASE = 'purchase', 'Purchase'
        PAYMENT = 'payment', 'Payment'
        EXPENSE = 'expense', 'Expense'
        RESTOCK = 'restock', 'Restock'
        SYSTEM = 'system', 'System'
        INSIGHT = 'insight', 'Insight'

    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'

    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=30, choices=Types.choices, default=Types.SYSTEM)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class BackupRecord(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='backups')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    file_name = models.CharField(max_length=255)
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
