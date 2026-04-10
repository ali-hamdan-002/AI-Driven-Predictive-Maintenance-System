from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

class Filter(models.Model):
    class ModelType(models.TextChoices):
        model1 = 'model1',
        model2 = 'model2',
        model3 = 'model3',
        model4 = 'model4'
    id = models.AutoField(primary_key=True)
    model = models.CharField(max_length=6, choices=ModelType.choices)
    age = models.PositiveBigIntegerField()
    location = models.JSONField(null=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="filters",
        default=1
    )
    
class FilterEventBase(models.Model):
    filter = models.ForeignKey(
        Filter,
        on_delete=models.PROTECT,
    )
    from django.utils import timezone
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    
    class Meta:
        abstract = True
        ordering = ['-timestamp']
        
class Routine(FilterEventBase):
    volt = models.FloatField()
    rotate = models.FloatField()
    pressure = models.FloatField()
    vibration = models.FloatField()
    
class Error(FilterEventBase):
    class ErrorType(models.TextChoices):
        error1 = 'clogging'
        error2 = 'pressure_drop'
        error3 = 'seal_leak'
        error4 = 'sensor_fault'
        error5 = 'error5'

    type = models.CharField(choices=ErrorType.choices)
    
class Failure(FilterEventBase):
    class ComponentType(models.TextChoices):
        comp1 = 'pre_filter'
        comp2 = 'membrane'
        comp3 = 'carbon'
        comp4 = 'uv_bulb'
    
    component_type = models.CharField(choices=ComponentType.choices)
    
class Maintenance(FilterEventBase):
    class ComponentType(models.TextChoices):
        comp1 = 'pre_filter'
        comp2 = 'membrane'
        comp3 = 'carbon'
        comp4 = 'uv_bulb'
        
    class SourceType(models.TextChoices):
        MODEL = 'model', 'Model'
        USER = 'user', 'User'
        
    class Type(models.TextChoices):
        PREDICTIVE = 'predictive', 'Predictive'
        FAILURE = 'failure', 'Failure'
        
    class Status(models.TextChoices):
        IN_QUEUE = 'in_queue'
        PENDING_MAINTENANCE = 'pending_maintenance'
        DONE = 'done', 'Done'
    
    component_type = models.CharField(choices=ComponentType.choices)
    source = models.CharField(choices=SourceType.choices, default=SourceType.MODEL)
    type = models.CharField(choices=Type.choices, default=Type.PREDICTIVE)
    status = models.CharField(choices=Status.choices, default=Status.IN_QUEUE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING
    )
    model_maintenance = models.ForeignKey(
        'ModelMaintenance',
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )
    
    def clean(self):
        if self.status == self.Status.PENDING_MAINTENANCE and self.user is None:
            raise ValidationError({'user': 'User must be provided when status is "pending maintenance".'})
        if self.status == self.Status.IN_QUEUE and self.user is not None:
            raise ValidationError({'user': 'User must be null when source is "in queue".'})
        
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class ModelMaintenance(FilterEventBase):
    class ComponentType(models.TextChoices):
        comp1 = 'pre_filter'
        comp2 = 'membrane'
        comp3 = 'carbon'
        comp4 = 'uv_bulb'
        
    class Feedback(models.TextChoices):
        GOOD = 'good', 'Good'
        BAD = 'bad', 'Bad'
    
    component_type = models.CharField(choices=ComponentType.choices)
    feedback = models.CharField(choices=Feedback.choices)
    accept = models.BooleanField(null=False, default=False)
