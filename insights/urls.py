from django.urls import path
from . import views
urlpatterns = [
    path('recommendations/', views.insights_home, name='insights_home'),
    path('recommendations/<int:pk>/<str:status>/', views.insight_update_status, name='insight_update_status'),
    path('restocking/', views.restocking_list, name='restocking_list'),
    path('restocking/<int:pk>/<str:status>/', views.restock_update_status, name='restock_update_status'),
]
