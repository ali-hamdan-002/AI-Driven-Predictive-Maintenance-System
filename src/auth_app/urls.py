# app/urls.py
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenBlacklistView
)
from .views import (
    ActivationRedirectView,
    ReceptionistCreateUserView,
    UserList,
    RegisterFCMDeviceView,
    FCMDeviceStatusView
)

urlpatterns = [
    path('register-fcm-device/', RegisterFCMDeviceView.as_view(), name='register-fcm-device'),
    path('fcm-device-status/', FCMDeviceStatusView.as_view(), name='fcm-device-status'),
    # Custom registration
    path('register/', ReceptionistCreateUserView.as_view(), name='register'),

    # JWT Authentication
    path('jwt/create/', TokenObtainPairView.as_view(), name='jwt-create'),
    path('jwt/refresh/', TokenRefreshView.as_view(), name='jwt-refresh'),
    path('jwt/blacklist/', TokenBlacklistView.as_view(), name='jwt-blacklist'),

    # Specific Djoser / custom endpoints
    path('users/activation/', ActivationRedirectView.as_view(), name='user_activation'),
    path("users/", UserList.as_view(), name='user_list'),
]
