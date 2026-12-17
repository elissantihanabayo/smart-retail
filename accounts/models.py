from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Roles(models.TextChoices):
        OWNER = 'owner', 'Business Owner'
        MANAGER = 'manager', 'Manager'
        CASHIER = 'cashier', 'Cashier'
        STOCK_MANAGER = 'stock_manager', 'Stock Manager'
        ACCOUNTANT = 'accountant', 'Accountant'

    business = models.ForeignKey('core.Business', on_delete=models.CASCADE, null=True, blank=True, related_name='users')
    role = models.CharField(max_length=30, choices=Roles.choices, default=Roles.OWNER)
    phone = models.CharField(max_length=30, blank=True)
    is_active_user = models.BooleanField(default=True)

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_owner(self):
        return self.role == self.Roles.OWNER or self.is_superuser

    @property
    def is_manager(self):
        return self.role == self.Roles.MANAGER

    @property
    def can_manage_users(self):
        return self.is_owner

    @property
    def can_view_financials(self):
        return self.role in {self.Roles.OWNER, self.Roles.MANAGER, self.Roles.ACCOUNTANT} or self.is_superuser

    @property
    def can_sell(self):
        return self.role in {self.Roles.OWNER, self.Roles.MANAGER, self.Roles.CASHIER} or self.is_superuser

    @property
    def can_manage_stock(self):
        return self.role in {self.Roles.OWNER, self.Roles.MANAGER, self.Roles.STOCK_MANAGER} or self.is_superuser

    @property
    def can_record_expenses(self):
        return self.role in {self.Roles.OWNER, self.Roles.MANAGER, self.Roles.ACCOUNTANT} or self.is_superuser

    @property
    def can_view_reports(self):
        return self.role in {self.Roles.OWNER, self.Roles.MANAGER, self.Roles.ACCOUNTANT, self.Roles.STOCK_MANAGER} or self.is_superuser
