from django.db import models
from django.conf import settings


class BusinessInsight(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        REVIEWED = 'reviewed', 'Reviewed'
        ACCEPTED = 'accepted', 'Accepted'
        DISMISSED = 'dismissed', 'Dismissed'
        COMPLETED = 'completed', 'Completed'
    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='insights')
    title = models.CharField(max_length=200)
    issue = models.CharField(max_length=255)
    observation = models.TextField()
    explanation = models.TextField(blank=True)
    recommendation = models.TextField()
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    metric_value = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class RestockingRecommendation(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ORDERED = 'ordered', 'Ordered'
        RESOLVED = 'resolved', 'Resolved'
        DISMISSED = 'dismissed', 'Dismissed'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, related_name='restock_recommendations')
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE, related_name='restock_recommendations')
    current_stock = models.IntegerField(default=0)
    minimum_stock = models.IntegerField(default=0)
    avg_daily_sales = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    suggested_quantity = models.IntegerField(default=0)
    days_until_stockout = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
