from django.urls import path
from . import views
urlpatterns = [
    path('purchases/', views.purchases_list, name='purchases_list'),
    path('purchases/add/', views.purchase_create, name='purchase_create'),
    path('purchases/<int:pk>/', views.purchase_detail, name='purchase_detail'),
    path('purchases/<int:pk>/receive/', views.purchase_receive, name='purchase_receive'),
    path('purchases/<int:pk>/add-payment/', views.purchase_add_payment, name='purchase_add_payment'),
    path('pos/', views.pos_view, name='pos'),
    path('sales/', views.sales_list, name='sales_list'),
    path('sales/<int:pk>/', views.sale_detail, name='sale_detail'),
    path('sales/<int:pk>/add-payment/', views.sale_add_payment, name='sale_add_payment'),
    path('sales/<int:pk>/return/', views.sale_return_view, name='sale_return'),
]
