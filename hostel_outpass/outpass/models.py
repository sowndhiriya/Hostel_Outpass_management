from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class StudentProfile(models.Model):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    roll_number = models.CharField(max_length=20, unique=True)   # Register Number
    mobile_number = models.CharField(max_length=15)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    branch = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.roll_number})"


STATUS_CHOICES = [
    ('Pending', 'Pending'),
    ('Approved', 'Approved'),
    ('Rejected', 'Rejected'),
]


class OutpassRequest(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    # ✅ New fields
    student_name = models.CharField(max_length=100, blank=True, null=True)
    register_number = models.CharField(max_length=20, blank=True, null=True)
    branch = models.CharField(max_length=50)
    department = models.CharField(max_length=50)
    reason = models.TextField()
    from_time = models.DateTimeField()
    to_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    reason_for_rejection = models.TextField(null=True, blank=True)  # matches DB
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student_name or self.student.user.username} - {self.reason}"
