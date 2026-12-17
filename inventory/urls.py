from django.urls import path
from . import views
urlpatterns = [
    path('', views.inventory_list, name='inventory_list'),
    path('movements/', views.movements_list, name='movements_list'),
    path('adjustments/', views.adjustments_list, name='adjustments_list'),
    path('adjustments/add/', views.adjustment_create, name='adjustment_create'),
]
