from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = 'client', 'Client'
        MAINTENANCE_WORKER = 'maintenance_worker', 'Maintenance_Worker'
        RECEPTIONIST = 'receptionist', 'Receptionist'
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT
    )