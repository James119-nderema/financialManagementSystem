
from django.contrib import admin
from django.urls import path, include
from templates import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('accountant/', include('accountant.urls')),
    path('parent/', include('parent.urls')),
    path('mpesa/', include('django_daraja.urls')),
]