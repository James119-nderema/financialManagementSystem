from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.accountant_login, name='accountant_login'),
    path('register/', views.accountant_register, name='accountant_register'),
    path('dashboard/', views.accountant_dashboard, name='accountant_dashboard'),
    path('student_upload/', views.student_upload, name='student_upload'),
    path('students/', views.student_list, name='student_list'),
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/create/', views.invoice_create, name='invoice_create'),
    path('invoices/<int:invoice_id>/', views.invoice_detail, name='invoice_detail'),
    path('invoices/<int:invoice_id>/delete/', views.invoice_delete, name='invoice_delete'),
    path('logout/', views.accountant_logout, name='accountant_logout'),
]