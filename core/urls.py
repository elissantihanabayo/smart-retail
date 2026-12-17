from django.urls import path
from . import views
urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/<int:pk>/read/', views.notification_read, name='notification_read'),
    path('notifications/read-all/', views.notifications_read_all, name='notifications_read_all'),
    path('audit-logs/', views.audit_logs, name='audit_logs'),
    path('settings/', views.settings_view, name='settings'),
    path('backups/', views.backups_view, name='backups'),
    path('backups/download-db/', views.backup_download_db, name='backup_download_db'),
]
