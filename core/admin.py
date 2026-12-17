from django.contrib import admin
from .models import Business, BusinessSetting, AuditLog, Notification, BackupRecord

admin.site.register(Business)
admin.site.register(BusinessSetting)
admin.site.register(AuditLog)
admin.site.register(Notification)
admin.site.register(BackupRecord)
