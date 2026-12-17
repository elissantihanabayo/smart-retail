from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Business / Role', {'fields': ('business', 'role', 'phone', 'is_active_user')}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'business', 'is_active')
    list_filter = ('role', 'is_active', 'business')
