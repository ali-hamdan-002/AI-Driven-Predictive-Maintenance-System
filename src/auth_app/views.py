import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from django_filters import rest_framework as filters
from django.http import HttpResponse
from django.views import View
from .permissions import IsReceptionist
from .serializers import CustomUserCreateSerializer
from auth_app.models import User
from django.shortcuts import render
from rest_framework import generics
from rest_framework import status
from fcm_django.models import FCMDevice


class ActivationRedirectView(View):
    def get(self, request, uid, token):
        
        response = requests.post('http://127.0.0.1:8000/auth/users/activation/', json={
            "uid": uid,
            "token": token
        })

        if response.status_code == 204:
            return HttpResponse("Account activated successfully.")
        else:
            return HttpResponse("Activation failed.", status=400)
        
class UserFilter(filters.FilterSet):
    class Meta:
        model = User
        fields = {
            'id': ['exact'],
            'role': ['exact'],
        }

class UserList(APIView):
    permission_classes = [IsAuthenticated, IsReceptionist]
    
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = UserFilter
    
    def get(self, request):
        queryset = User.objects.all()
        
        for backend in self.filter_backends:
                queryset = backend().filter_queryset(request, queryset, self)
                
        paginator = LimitOffsetPagination()
        default_limit = getattr(api_settings, "PAGE_SIZE", None)
        if default_limit:
            default_limit = paginator.default_limit
            
        page = paginator.paginate_queryset(queryset=queryset, request=request, view=self)
        if page is not None:
            serializer = CustomUserCreateSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        
        serializer = CustomUserCreateSerializer(queryset, many=True)
        return Response(serializer.data)

class ReceptionistCreateUserView(generics.CreateAPIView):
    serializer_class = CustomUserCreateSerializer
    permission_classes = [IsAuthenticated, IsReceptionist]

class RegisterFCMDeviceView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        registration_id = request.data.get('registration_id')
        device_type = request.data.get('type', 'android')  # Default to 'android'
        
        if not registration_id:
            return Response(
                {"error": "registration_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Use the authenticated user from the request
        user = request.user
        
        # Create or update the FCM device
        try:
            fcm_device, created = FCMDevice.objects.get_or_create(
                registration_id=registration_id,
                defaults={
                    'user': user,
                    # 'type': device_type,
                    'active': True
                }
            )
            
            # If device already exists, update it
            if not created:
                fcm_device.user = user
                fcm_device.type = device_type
                fcm_device.active = True
                fcm_device.save()
            
            return Response(
                {
                    "message": "Device registered successfully",
                    "created": created,
                    "device_id": fcm_device.id
                },
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {"error": f"Failed to register device: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from fcm_django.models import FCMDevice

class FCMDeviceStatusView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Get all devices for the current user
        devices = FCMDevice.objects.filter(user=request.user)
        
        # Check if user has any devices
        has_devices = devices.exists()
        
        # Get active device count
        active_devices_count = devices.filter(active=True).count()
        
        # Prepare device information
        device_list = []
        for device in devices:
            device_list.append({
                "id": device.id,
                "registration_id": device.registration_id,
                "type": device.type,
                "active": device.active,
                "date_created": device.date_created
            })
        
        return Response({
            "has_devices": has_devices,
            "device_count": devices.count(),
            "active_device_count": active_devices_count,
            "devices": device_list
        }, status=status.HTTP_200_OK)