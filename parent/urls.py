from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.parent_login, name='parent_login'),
    path('register/', views.parent_register, name='parent_register'),
    path('dashboard/', views.parent_dashboard, name='parent_dashboard'),
    path('fee-balance/', views.fee_balance, name='fee_balance'),
    path('payment-history/', views.payment_history, name='payment_history'),
    path('make-payment/', views.make_payment, name='make_payment'),
    path('mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
    path('logout/', views.parent_logout, name='parent_logout'),
]