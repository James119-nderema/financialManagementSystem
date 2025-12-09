from django.db import models
from django.contrib.auth.models import User
from accountant.models import Student


class Parent(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='parents')
    phone = models.CharField(max_length=15, blank=True)
    relationship = models.CharField(max_length=20, choices=[
        ('Father', 'Father'),
        ('Mother', 'Mother'),
        ('Guardian', 'Guardian')
    ], default='Guardian')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - Parent of {self.student.full_name}"
