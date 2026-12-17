from django.urls import path
from . import views
urlpatterns = [
    path('expenses/', views.expenses_list, name='expenses_list'),
    path('expenses/add/', views.expense_create, name='expense_create'),
    path('expenses/<int:pk>/edit/', views.expense_edit, name='expense_edit'),
    path('expenses/<int:pk>/delete/', views.expense_delete, name='expense_delete'),
    path('expense-categories/', views.expense_categories, name='expense_categories'),
]
