from django.urls import path
from . import views
urlpatterns = [
    path('', views.reports_home, name='reports_home'),
    path('sales/', views.sales_report, name='sales_report'),
    path('inventory/', views.inventory_report, name='inventory_report'),
    path('profit-loss/', views.profit_loss_report, name='profit_loss_report'),
    path('outstanding/', views.outstanding_report, name='outstanding_report'),
]
