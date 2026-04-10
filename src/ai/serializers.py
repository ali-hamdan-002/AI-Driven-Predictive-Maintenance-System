from django.contrib.auth import get_user_model
from rest_framework import serializers
from ai.models import Filter, Error, Failure, Routine, Maintenance, ModelMaintenance
from auth_app.models import User

class FilterNestedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Filter
        fields = ['id', 'model', 'age', 'location', 'user']
        read_only_fields = ['id']
        
    def validate_id(self, value):
        if Filter.objects.filter(id=value).exists():
            raise serializers.ValidationError("A Filter with this ID already exists.")
        return value
        
class RoutineSerializer(serializers.ModelSerializer):
    filter_id = serializers.PrimaryKeyRelatedField(
        source = 'filter',
        queryset = Filter.objects.all(),
        write_only = True
    )
    filter = FilterNestedSerializer(read_only=True)
    
    class Meta:
        model = Routine
        fields = ['id', 'filter_id', 'filter', 'timestamp', 'volt', 'rotate', 'pressure', 'vibration']
        read_only_fields = ['id', 'filter']
        
    def validate(self, data):
        valid_fields = set(self.fields.keys())
        provided_fields = set(self.initial_data.keys())
        unknown_fields = provided_fields - valid_fields
        if unknown_fields:
            raise serializers.ValidationError({
                "error": f"Unknown field(s): {', '.join(unknown_fields)}"
            })
        return data
    
    @classmethod
    def for_read(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'read'
        return cls(*args, **kwargs)

    @classmethod
    def for_write(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'write'
        return cls(*args, **kwargs)


    def get_fields(self):
        fields = super().get_fields()
        mode = self.context.get('_mode', 'read')
        nested_filter = self.context.get('_nested_in_filter', False)

        if mode == 'write':
            fields.pop('filter', None)

        if nested_filter:
            fields.pop('filter', None)

        return fields
        
class ErrorSerializer(serializers.ModelSerializer):
    filter = FilterNestedSerializer(read_only=True)
    filter_id = serializers.PrimaryKeyRelatedField(
        source='filter',
        queryset=Filter.objects.all(),
        write_only=True
    )
    
    class Meta:
        model = Error
        fields = ['id', 'type', 'filter', 'filter_id', 'timestamp']
    
    def validate(self, data):
        valid_fields = set(self.fields.keys())
        provided_fields = set(self.initial_data.keys())
        unknown_fields = provided_fields - valid_fields
        if unknown_fields:
            raise serializers.ValidationError({
                "error": f"Unknown field(s): {', '.join(unknown_fields)}"
            })
        return data
    
    @classmethod
    def for_read(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'read'
        return cls(*args, **kwargs)

    @classmethod
    def for_write(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'write'
        return cls(*args, **kwargs)


    def get_fields(self):
        fields = super().get_fields()
        mode = self.context.get('_mode', 'read')
        nested_filter = self.context.get('_nested_in_filter', False)

        if mode == 'write':
            fields.pop('filter', None)

        if nested_filter:
            fields.pop('filter', None)

        return fields
          
class FailureSerializer(RoutineSerializer):
    filter = FilterNestedSerializer(read_only=True)
    filter_id = serializers.PrimaryKeyRelatedField(
        source='filter',
        queryset=Filter.objects.all(),
        write_only=True
    )
    
    class Meta(RoutineSerializer.Meta):
        model = Failure
        fields = ['id', 'filter_id', 'filter', 'timestamp', 'component_type']
        
    def validate(self, data):
        valid_fields = set(self.fields.keys())
        provided_fields = set(self.initial_data.keys())
        unknown_fields = provided_fields - valid_fields
        if unknown_fields:
            raise serializers.ValidationError({
                "error": f"Unknown field(s): {', '.join(unknown_fields)}"
            })
        return data
    
     
    @classmethod
    def for_read(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'read'
        return cls(*args, **kwargs)

    @classmethod
    def for_write(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'write'
        return cls(*args, **kwargs)


    def get_fields(self):
        fields = super().get_fields()
        mode = self.context.get('_mode', 'read')
        nested_filter = self.context.get('_nested_in_filter', False)

        if mode == 'write':
            fields.pop('filter', None)

        if nested_filter:
            fields.pop('filter', None)

        return fields

class MaintenanceSerializer(RoutineSerializer):
    filter = FilterNestedSerializer(read_only=True)
    filter_id = serializers.PrimaryKeyRelatedField(
        source='filter',
        queryset=Filter.objects.all(),
        write_only=True
    )
    
    class Meta(RoutineSerializer.Meta):
        model = Maintenance
        fields = ['id', 'filter_id', 'filter', 'timestamp', 'component_type', 'user', 'source', 'type', 'status']
        
    def validate(self, data):
        valid_fields = set(self.fields.keys())
        provided_fields = set(self.initial_data.keys())
        unknown_fields = provided_fields - valid_fields
        if unknown_fields:
            raise serializers.ValidationError({
                "error": f"Unknown field(s): {', '.join(unknown_fields)}"
            })
    
        status = data.get('status')
        user = data.get('user')
        if status == Maintenance.Status.PENDING_MAINTENANCE and not user:
            raise serializers.ValidationError({"user": "User is required when status is 'pending maintenance'."})
        if status == Maintenance.Status.IN_QUEUE and user is not None:
            raise serializers.ValidationError({"user": "User must be null when status is 'in queue'."})
        
        return data
    
    @classmethod
    def for_read(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'read'
        return cls(*args, **kwargs)

    @classmethod
    def for_write(cls, *args, **kwargs):
        kwargs.setdefault('context', {})['_mode'] = 'write'
        return cls(*args, **kwargs)


    def get_fields(self):
        fields = super().get_fields()
        mode = self.context.get('_mode', 'read')
        nested_filter = self.context.get('_nested_in_filter', False)

        if mode == 'write':
            fields.pop('filter', None)

        if nested_filter:
            fields.pop('filter', None)

        return fields
    
class ModelMaintenanceSerializer(RoutineSerializer):
    filter = FilterNestedSerializer(read_only=True)
    filter_id = serializers.PrimaryKeyRelatedField(
        source='filter',
        queryset=Filter.objects.all(),
        write_only=True
    )
    
    class Meta(RoutineSerializer.Meta):
        model = ModelMaintenance
        fields = ['id', 'filter_id', 'filter', 'timestamp', 'component_type', 'feedback', 'accept']
        
    def validate(self, data):
        valid_fields = set(self.fields.keys())
        provided_fields = set(self.initial_data.keys())
        unknown_fields = provided_fields - valid_fields
        if unknown_fields:
            raise serializers.ValidationError({
                "error": f"Unknown field(s): {', '.join(unknown_fields)}"
            })
        
        return data
    
class FilterSerializer(serializers.ModelSerializer):
    errors = serializers.SerializerMethodField()
    failures = serializers.SerializerMethodField()
    routines = serializers.SerializerMethodField()
    maintenances = serializers.SerializerMethodField()
    class Meta:
        model = Filter
        fields = ['id', 'model', 'age', 'location', 'user','errors', 'maintenances', 'failures', 'routines']

    @classmethod
    def for_read(cls, *args, **kwargs):
        ctx = kwargs.setdefault('context', {})
        ctx['_mode'] = 'read'
        return cls(*args, **kwargs)

    @classmethod
    def for_write(cls, *args, **kwargs):
        ctx = kwargs.setdefault('context', {})
        ctx['_mode'] = 'write'
        return cls(*args, **kwargs)
    
    def get_fields(self):
        fields = super().get_fields()
        mode = self.context.get('_mode', 'read')
        if mode == 'write':
            for f in ('errors', 'failures', 'routines', 'maintenances'):
                fields.pop(f, None)
        return fields
    
    def _serialize_latest(self, obj, attr, serializer_cls):
        items = getattr(obj, attr, None)
        if items is None:
            manager_name = {
                'latest_errors': 'error_set',
                'latest_failures': 'failure_set',
                'latest_routines': 'routine_set',
                'latest_maintenances': 'maintenance_set',
            }[attr]
            items = getattr(obj, manager_name).order_by('-timestamp')[:5]
        return serializer_cls(items, many=True, context=self.context).data
    
    def get_errors(self, obj):
        errors_qs = getattr(obj, 'latest_errors', None) or obj.error_set.order_by('-timestamp')[:5]
        return ErrorSerializer.for_read(
            errors_qs,
            many=True,
            context={**self.context, '_nested_in_filter': True}
        ).data

    def get_failures(self, obj):
        failures_qs = getattr(obj, 'latest_failures', None) or obj.failure_set.order_by('-timestamp')[:5]
        return FailureSerializer.for_read(
            failures_qs,
            many=True,
            context={**self.context, '_nested_in_filter': True}
        ).data

    def get_routines(self, obj):
        routines_qs = getattr(obj, 'latest_routines', None) or obj.routine_set.order_by('-timestamp')[:5]
        return RoutineSerializer.for_read(
            routines_qs,
            many=True,
            context={**self.context, '_nested_in_filter': True}
        ).data

    def get_maintenances(self, obj):
        maintenances_qs = getattr(obj, 'latest_maintenances', None) or obj.maintenance_set.order_by('-timestamp')[:5]
        return MaintenanceSerializer.for_read(
            maintenances_qs,
            many=True,
            context={**self.context, '_nested_in_filter': True}
        ).data
    
    def validate_id(self, value):
        if Filter.objects.filter(id=value).exists():
            raise serializers.ValidationError("A Filter with this ID already exists.")
        return value  

class MaintenanceAssignSerializer(serializers.Serializer):
    user_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), source='user')
    User = get_user_model()
    
    def validate_user(self, value):
        if getattr(value, 'role', None) != User.Role.MAINTENANCE_WORKER:
            raise serializers.ValidationError("Assigned user is not authorized ")
        return value
    
class ModelMaintenanceReviewSerializer(serializers.ModelSerializer):
    feedback = serializers.ChoiceField(choices=ModelMaintenance.Feedback.choices)
    
    class Meta:
        model = ModelMaintenance
        fields = ['id', 'feedback', 'accept']
        read_only_fields = ['id']