from django.db import transaction
from django.db.models import Prefetch, Exists, OuterRef
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.settings import api_settings
from rest_framework.permissions import IsAuthenticated
from django_filters import rest_framework as filters
from django.shortcuts import get_object_or_404
from ai.models import Filter, Routine, Error, Failure, Maintenance, ModelMaintenance
from ai.serializers import (
    FilterSerializer,
    RoutineSerializer,
    ErrorSerializer,
    FailureSerializer,
    MaintenanceSerializer,
    ModelMaintenanceSerializer,
    MaintenanceAssignSerializer,
    ModelMaintenanceReviewSerializer,
)
from auth_app.permissions import IsClient, IsMaintenance_Worker, IsReceptionist

class FilterFilter(filters.FilterSet):
    class Meta:
        model = Filter
        fields = {
            'id': ['exact'],
            'model': ['exact'],
            'age': ['exact', 'gte', 'lte', 'gt', 'lt'],
            'user': ['exact'],
        }

class FilterList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = FilterFilter
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        User = get_user_model()
        base_qs = Filter.objects.prefetch_related(
                Prefetch('error_set', queryset=Error.objects.order_by('-timestamp')[:5], to_attr='latest_errors'),
                Prefetch('failure_set', queryset=Failure.objects.order_by('-timestamp')[:5], to_attr='latest_failures'),
                Prefetch('routine_set', queryset=Routine.objects.order_by('-timestamp')[:5], to_attr='latest_routines'),
                Prefetch('maintenance_set', queryset=Maintenance.objects.order_by('-timestamp')[:5], to_attr='latest_maintenances'),
            )
        if IsReceptionist().has_permission(request, self):
            queryset = base_qs.all()
        
        elif IsClient().has_permission(request, self):
            queryset = base_qs.filter(user=request.user)
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = FilterSerializer.for_read(page, many=True, context={'request': request})
            return paginator.get_paginated_response(serializer.data)
        
        serializer = FilterSerializer.for_read(queryset, many=True, context={'request': request})
        return Response(serializer.data)
        
    def post(self, request):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = FilterSerializer.for_write(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        filter = serializer.save()
        read_serializer = FilterSerializer.for_write(filter, context={'request': request})
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)
    
class FilterDetail(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        base_qs = Filter.objects.prefetch_related(
                Prefetch('error_set', queryset=Error.objects.order_by('-timestamp')[:5], to_attr='latest_errors'),
                Prefetch('failure_set', queryset=Failure.objects.order_by('-timestamp')[:5], to_attr='latest_failures'),
                Prefetch('routine_set', queryset=Routine.objects.order_by('-timestamp')[:5], to_attr='latest_routines'),
                Prefetch('maintenance_set', queryset=Maintenance.objects.order_by('-timestamp')[:5], to_attr='latest_maintenances'),
            )
        if IsReceptionist().has_permission(request, self):
            filter = get_object_or_404(
                base_qs,
                pk=pk
            )
        elif IsClient().has_permission(request, self):
            filter = get_object_or_404(
                base_qs.filter(user=request.user),
                pk=pk
            )
        serializer = FilterSerializer.for_read(filter, context={'request': request})
        return Response(serializer.data)
        
    def patch(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        filter = get_object_or_404(Filter, pk=pk)
        serializer = FilterSerializer.for_write(filter, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    
    def delete(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        filter = get_object_or_404(Filter, pk=pk)
        related_models = [
            ('errors', filter.error_set.count()),
            ('failures', filter.failure_set.count()),
            ('routines', filter.routine_set.count()),
            ('maintenance', filter.maintenance_set.count()),
        ]
        
        conflicts = {
            model_name: related_objects
            for model_name, related_objects in related_models
            if related_objects > 0
        }
        
        if conflicts:
            return Response(
                data=f"Cannot delete filter with existing relationships: {conflicts}",
                status=status.HTTP_405_METHOD_NOT_ALLOWED
            )
        
        filter.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class RoutineFilter(filters.FilterSet):
    class Meta:
        model = Routine
        fields = {
            'id': ['exact'],
            'filter': ['exact'],
            'volt': ['exact', 'gte', 'lte', 'gt', 'lt'],
            'rotate': ['exact', 'gte', 'lte', 'gt', 'lt'],
            'pressure': ['exact', 'gte', 'lte', 'gt', 'lt'],
            'vibration': ['exact', 'gte', 'lte', 'gt', 'lt'],
            'timestamp': ['exact', 'gte', 'lte', 'gt', 'lt'],
        }

class RoutineList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = RoutineFilter
    # permission_classes = [IsAuthenticated]
    
    def get(self, request):
        User = get_user_model()
        if IsReceptionist().has_permission(request, self):
            queryset = Routine.objects.select_related('filter').order_by('-timestamp').all()
        
        elif IsClient().has_permission(request, self):
            queryset = Routine.objects.select_related('filter').filter(filter__user=request.user).order_by('-timestamp')
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = RoutineSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = RoutineSerializer(queryset, many=True)
        return Response(serializer.data)
        
    def post(self, request):
        # if not IsReceptionist().has_permission(request, self):
        #     return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = RoutineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        routine = serializer.save()
        read_serializer = RoutineSerializer(routine)
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)
    
class RoutineDetail(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if IsReceptionist().has_permission(request, self):
            routine = get_object_or_404(
                Routine.objects.select_related('filter'),
                pk=pk
            )
        elif IsClient().has_permission(request, self):
            routine = get_object_or_404(
                Routine.objects.select_related('filter').filter(filter__user=request.user),
                pk=pk
            )
        serializer = RoutineSerializer(routine)
        return Response(serializer.data)
    
    def patch(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        routine = get_object_or_404(Routine.objects.select_related('filter'), pk=pk)
        serializer = RoutineSerializer(routine, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    def delete(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        routine = get_object_or_404(Routine.objects.select_related('filter'), pk=pk)
        routine.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class ErrorFilter(filters.FilterSet):
    class Meta:
        model = Error
        fields = {
            'id': ['exact'],
            'type': ['exact'],
            'filter': ['exact'],
            'timestamp': ['exact', 'gte', 'lte', 'gt', 'lt'],
        }

class ErrorList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = ErrorFilter
    permission_classes = [IsAuthenticated]
     
    def get(self, request):
        if IsReceptionist().has_permission(request, self):
            queryset = Error.objects.select_related('filter').order_by('-timestamp').all()
        
        elif IsClient().has_permission(request, self):
            queryset = Error.objects.select_related('filter').filter(filter__user=request.user).order_by('-timestamp')
            
        elif IsMaintenance_Worker().has_permission(request, self):
            maintenance_subquery = Maintenance.objects.filter(filter_id=OuterRef('filter_id'), user=request.user)
            queryset = Error.objects.select_related('filter').filter(Exists(maintenance_subquery)).order_by('-timestamp')
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = ErrorSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = ErrorSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = ErrorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        id = serializer.validated_data["filter"].id
        filter = get_object_or_404(Filter.objects.filter(pk=id))
        
        if IsClient().has_permission(request, self) and filter.user != request.user:
            return Response(
                {"detail": "Not your Filter"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        error = serializer.save()
        read_serializer = ErrorSerializer(error)
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)
        
class ErrorDetail(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if IsReceptionist().has_permission(request, self):
            error = get_object_or_404(
                Error.objects.select_related('filter'),
                pk=pk
            )
        elif IsClient().has_permission(request, self):
            error = get_object_or_404(
                Error.objects.select_related('filter').filter(filter__user=request.user),
                pk=pk
            )
        serializer = ErrorSerializer(error)
        return Response(serializer.data)
    
    def patch(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        error = get_object_or_404(Error.objects.select_related('filter'), pk=pk)
        serializer = ErrorSerializer(error, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    def delete(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        error = get_object_or_404(Error.objects.select_related('filter'), pk=pk)
        error.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class FailureFilter(filters.FilterSet):
    class Meta:
        model = Failure
        fields = {
            'id': ['exact'],
            'component_type': ['exact'],
            'filter': ['exact'],
            'timestamp': ['exact', 'gte', 'lte', 'gt', 'lt'],
        }

class FailureList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = FailureFilter
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if IsReceptionist().has_permission(request, self):
            queryset = Failure.objects.select_related('filter').order_by('-timestamp').all()
        
        elif IsClient().has_permission(request, self):
            queryset = Failure.objects.select_related('filter').filter(filter__user=request.user).order_by('-timestamp')
            
        elif IsMaintenance_Worker().has_permission(request, self):
            maintenance_subquery = Maintenance.objects.filter(filter_id=OuterRef('filter_id'), user=request.user)
            queryset = Failure.objects.select_related('filter').filter(Exists(maintenance_subquery)).order_by('-timestamp')
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = FailureSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = FailureSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = FailureSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        id = serializer.validated_data["filter"].id
        filter = get_object_or_404(Filter, pk=id)   
        
        if IsClient().has_permission(request, self) and filter.user != request.user:
            return Response(
                {"detail": "Not your Filter"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        failure = serializer.save()
        
        Maintenance.objects.create(
            filter_id=failure.filter_id,
            component_type=failure.component_type,
            source=Maintenance.SourceType.USER,
            type=Maintenance.Type.FAILURE,
            status=Maintenance.Status.IN_QUEUE,
        )
        
        read_serializer = FailureSerializer(failure)
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)

class FailureDetail(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if IsReceptionist().has_permission(request, self):
            failure = get_object_or_404(
                Failure.objects.select_related('filter'),
                pk=pk
            )
        elif IsClient().has_permission(request, self):
            failure = get_object_or_404(
                Failure.objects.select_related('filter').filter(filter__user=request.user),
                pk=pk
            )
        serializer = FailureSerializer(failure)
        return Response(serializer.data)
    
    def patch(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        failure = get_object_or_404(Failure.objects.select_related('filter'), pk=pk)
        serializer = FailureSerializer(failure, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    def delete(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        failure = get_object_or_404(Failure.objects.select_related('filter'), pk=pk)
        failure.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class MaintenanceFilter(filters.FilterSet):
    class Meta:
        model = Maintenance
        fields = {
            'id': ['exact'],
            'component_type': ['exact'],
            'source': ['exact'],
            'type': ['exact'],
            'status': ['exact'],
            'user': ['exact'],
            'filter': ['exact'],
            'timestamp': ['exact', 'gte', 'lte', 'gt', 'lt'],
        }

class MaintenanceList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = MaintenanceFilter
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        queryset = Maintenance.objects.select_related('filter').order_by('-timestamp').all()
        
        if IsMaintenance_Worker().has_permission(request, self):
            queryset = queryset.filter(user=request.user)
            
        elif IsClient().has_permission(request, self):
            queryset = queryset.filter(filter__user = request.user.id)
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = MaintenanceSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = MaintenanceSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        serializer = MaintenanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        maintenance = serializer.save()
        read_serializer = MaintenanceSerializer(maintenance)
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)
    
class MaintenanceDetail(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if IsReceptionist().has_permission(request, self):
            maintenance = get_object_or_404(
                Maintenance.objects.select_related('filter'),
                pk=pk
            )
        elif IsMaintenance_Worker().has_permission(request, self):
            maintenance = get_object_or_404(
                Maintenance.objects.select_related('filter').filter(user=request.user),
                pk=pk
            )
        elif IsClient().has_permission(request, self):
            maintenance = get_object_or_404(
                Maintenance.objects.select_related('filter').filter(filter__user=request.user),
                pk=pk
            )
        serializer = MaintenanceSerializer(maintenance)
        return Response(serializer.data)
    
    def patch(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        maintenance = get_object_or_404(Maintenance.objects.select_related('filter'), pk=pk)
        serializer = MaintenanceSerializer(maintenance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    def delete(self, request, pk):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        maintenance = get_object_or_404(Maintenance.objects.select_related('filter'), pk=pk)
        maintenance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
        
class ModelMaintenanceFilter(filters.FilterSet):
    class Meta:
        model = ModelMaintenance
        fields = {
            'id': ['exact'],
            'component_type': ['exact'],
            'feedback': ['exact'],
            'accept': ['exact'],
            'filter': ['exact'],
            'timestamp': ['exact', 'gte', 'lte', 'gt', 'lt'],
        }

class ModelMaintenanceList(APIView):
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = ModelMaintenanceFilter
    
    def get(self, request):
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        
        queryset = ModelMaintenance.objects.select_related('filter').order_by('-timestamp').all()
        
        for backend in self.filter_backends:
            queryset = backend().filter_queryset(request, queryset, self)
        
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = ModelMaintenanceSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = ModelMaintenanceSerializer(queryset, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = ModelMaintenanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        model_maintenance = serializer.save()
        read_serializer = ModelMaintenanceSerializer(model_maintenance)
        return Response(data=read_serializer.data, status=status.HTTP_201_CREATED)
###################################################################################################################

class MaintenanceAction(APIView):
    permission_classes = [IsAuthenticated]
      
    @transaction.atomic
    def get(self, request, pk):
        if not IsMaintenance_Worker().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        
        maintenance = get_object_or_404(Maintenance.objects.select_related('filter'), pk=pk)
        
        if maintenance.status != Maintenance.Status.PENDING_MAINTENANCE:
            return Response(
                {"detail": "Only maintenances with status 'pending_maintenance' can be changed."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        maintenance.status = Maintenance.Status.DONE
        
        maintenance.save()
        
        return Response(status=status.HTTP_200_OK)
    
    @transaction.atomic
    def post(self, request, pk):
        User = get_user_model()
        if not IsReceptionist().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        
        maintenance = get_object_or_404(Maintenance.objects.select_related('filter'), pk=pk)
        
        if maintenance.status != Maintenance.Status.IN_QUEUE:
            return Response(
                {"detail": "Only maintenances with status 'in_queue' can be assigned."},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = MaintenanceAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        worker = serializer.validated_data['user']
        
        if getattr(worker, 'role', None) != User.Role.MAINTENANCE_WORKER:
            return Response(
                {"user": "Assigned user must have role MAINTENANCE_WORKER."},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        maintenance.user = worker
        maintenance.status = Maintenance.Status.PENDING_MAINTENANCE
        
        maintenance.save()
        
        read_serializer = MaintenanceSerializer(maintenance)
        return Response(read_serializer.data, status=status.HTTP_200_OK)
    
class MaintenanceReview(APIView):
    @transaction.atomic
    def post(self, request, pk):
        if not IsMaintenance_Worker().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        
        maintenance = get_object_or_404(Maintenance.objects.select_related('filter'), pk=pk)
        
        if maintenance.user != request.user:
            return Response(
                {"detail": "Maintenance operation was not executed by you"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if maintenance.status != Maintenance.Status.DONE:
            return Response(
                {"detail": "Maintenance operation should be DONE"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        modelmaintenance = maintenance.model_maintenance
        
        if modelmaintenance is None:
            return Response(
                {"detail": "Not a Model prediction"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        modelmaintenance = get_object_or_404(ModelMaintenance.objects.filter(pk=modelmaintenance.id))
        
        serializer = ModelMaintenanceReviewSerializer(instance=modelmaintenance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)        
        serializer.save()
        
        read_serializer = ModelMaintenanceReviewSerializer(modelmaintenance)
        
        return Response(read_serializer.data, status=status.HTTP_200_OK)
    
class ModelMaintenanceAction(APIView):
    @transaction.atomic
    def get(self, request, pk):
        if not IsClient().has_permission(request, self):
            return Response(status=status.HTTP_403_FORBIDDEN)
        
        modelmaintenance = get_object_or_404(ModelMaintenance.objects.select_related('filter').filter(filter__user=request.user), pk=pk)
        
        if modelmaintenance.accept:
            return Response(
                {"detail": "You already Accepted the Maintenance"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        modelmaintenance.accept = True
        
        modelmaintenance.save()
        
        maintenance = Maintenance.objects.create(
            filter=modelmaintenance.filter,
            component_type=modelmaintenance.component_type,
            modelmaintenance=modelmaintenance
        )
        
        read_serializer = MaintenanceSerializer(maintenance)
        
        return Response(read_serializer.data, status=status.HTTP_200_OK)
    
    # @transaction.atomic
    # def post(self, request, pk):
    #     User = get_user_model()
    #     if not request.user or not request.user.is_authenticated or request.user.role != User.Role.MAINTENANCE_WORKER:
    #         return Response(status=status.HTTP_403_FORBIDDEN)
        
        # views.py

# ai/views.py
import json
import logging
from django.db import transaction
from django.http import JsonResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt

from .models import Routine, Filter

logger = logging.getLogger(__name__)

@csrf_exempt
def routines_from_arduino(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    # Log headers and raw body for debugging
    try:
        raw_body = request.body  # bytes
        body_text = raw_body.decode("utf-8", errors="replace")
    except Exception as e:
        body_text = f"<failed to decode body: {e}>"

    headers = {k: v for k, v in request.headers.items()}
    logger.debug("Incoming request headers: %s", headers)
    logger.debug("Incoming raw body (decoded): %s", body_text)
    print("DEBUG headers:", headers)
    print("DEBUG body:", body_text)

    # Try to parse JSON
    try:
        data = json.loads(body_text)
    except json.JSONDecodeError as e:
        # Return helpful error to the client and log the raw body
        msg = f"Invalid JSON: {e.msg} at pos {e.pos}"
        logger.warning("Invalid JSON received: %s -- body: %s", msg, body_text)
        return JsonResponse({"status": "error", "reason": "invalid_json", "detail": msg, "body": body_text}, status=400)

    # Required field check
    if "filter_id" not in data:
        logger.warning("Missing filter_id in payload: %s", data)
        return JsonResponse({"status": "error", "reason": "missing_field", "detail": "Missing field: filter_id"}, status=400)

    # Convert/validate numeric fields
    try:
        filter_id = int(data.get("filter_id"))
        volt = float(data.get("volt", 0))
        rotate = float(data.get("rotate", 0))
        pressure = float(data.get("pressure", 0))
        vibration = float(data.get("vibration", 0))
    except (TypeError, ValueError) as e:
        logger.warning("Bad data types: %s -- payload: %s", e, data)
        return JsonResponse({"status": "error", "reason": "bad_types", "detail": str(e)}, status=400)

    # Ensure Filter exists
    try:
        filter_obj = get_object_or_404(Filter, pk=filter_id)
    except Exception as e:
        logger.warning("Filter not found: id=%s, error=%s", filter_id, e)
        return JsonResponse({"status": "error", "reason": "filter_not_found", "detail": f"Filter id {filter_id} not found"}, status=404)

    # Create Routine inside transaction
    try:
        with transaction.atomic():
            routine = Routine.objects.create(
                filter=filter_obj,
                volt=volt,
                rotate=rotate,
                pressure=pressure,
                vibration=vibration
            )
    except Exception as e:
        logger.exception("Failed to create Routine from payload: %s", data)
        return JsonResponse({"status": "error", "reason": "db_error", "detail": str(e)}, status=500)

    # Success
    resp = {
        "status": "created",
        "message": "Routine created",
        "routine": {
            "id": routine.pk,
            "filter_id": filter_obj.pk,
            "volt": routine.volt,
            "rotate": routine.rotate,
            "pressure": routine.pressure,
            "vibration": routine.vibration,
            "timestamp": routine.timestamp.isoformat() if hasattr(routine, "timestamp") else None,
        }
    }
    logger.info("Routine created: %s", resp["routine"])
    return JsonResponse(resp, status=201)


# import numpy as np
# import tensorflow as tf
# from keras.models import load_model

# model = load_model("final_bidirectional_pdm_model.keras", compile=False)

# raw_sample = np.array([120, 167.061, 402.4612, 85.7626, 42.1197,
#                         0, 0, 0, 0, 0,
#                         2, 20, 2020, 5, 3, 2
# ])

# x = np.asarray(raw_sample).reshape(1, -1)

# y_pred = model.predict(x)

# print("raw model output: ", y_pred)

# feature_cols = ['voltage', 'flow_rate', 'water_pressure', 'filter_vibration',
#                    'error1', 'error2', 'error3', 'error4', 'error5',
#                    'age', 'year', 'month', 'day', 'hour', 'model_encoded']

# WINDOW_SIZE = 168
