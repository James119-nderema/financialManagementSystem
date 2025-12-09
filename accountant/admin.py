from django.contrib import admin
from .models import Accountant, Student, Payment, Invoice, InvoiceItem

admin.site.register(Accountant)
admin.site.register(Student)
admin.site.register(Payment)
admin.site.register(Invoice)
admin.site.register(InvoiceItem)
