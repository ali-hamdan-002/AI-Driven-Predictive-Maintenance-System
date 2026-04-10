from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
# router.register(r'filters', FilterViewSet, basename='filter')
# router.register(r'routines', RoutineViewSet, basename='routine')
# router.register(r'errors', ErrorViewSet, basename='error')
# router.register(r'failures', FailureViewSet, basename='failure')
# router.register(r'maintenances', MaintenanceViewSet, basename='maintenance')

urlpatterns = [
    path('api/', include(router.urls)),
    
    path('api/filters/', views.FilterList.as_view()),
    path('api/filters/<int:pk>/', views.FilterDetail.as_view()),
    
    path('api/routines/', views.RoutineList.as_view()),
    path('api/routines/<int:pk>/', views.RoutineDetail.as_view()),
    path('api/routines_from_arduino/', views.routines_from_arduino, name='routines-from-arduino'),

    path('api/errors/', views.ErrorList.as_view()),
    path('api/errors/<int:pk>', views.ErrorDetail.as_view()),
    
    path('api/failures/', views.FailureList.as_view()),
    path('api/failures/<int:pk>', views.FailureDetail.as_view()),
    
    path('api/maintenances/', views.MaintenanceList.as_view()),
    path('api/maintenances/<int:pk>', views.MaintenanceDetail.as_view()),
    
    path('api/maintenances/<int:pk>/action/', views.MaintenanceAction.as_view()),
    path('api/maintenances/<int:pk>/review/', views.MaintenanceReview.as_view()),
    
    
    path('api/modelmaintenances/', views.ModelMaintenanceList.as_view()),
    path('api/modelmaintenances/<int:pk>/action/', views.ModelMaintenanceAction.as_view()),
    
]
