from django.urls import path, include
from . import views

urlpatterns = [
    path('api/stats1/', views.stats1.as_view()),
    path('api/stats2/', views.stats2.as_view()),
    path('api/stats3/', views.stats3.as_view()),
    path('api/stats4/', views.stats4.as_view()),
    path('api/stats5/', views.stats5.as_view()),
    path('api/stats6/', views.stats6.as_view()),
    path('api/stats7/', views.stats7.as_view()),
    path('api/stats8/', views.stats8.as_view()),
    path('api/stats9/', views.stats9.as_view()),
    path('api/stats10/', views.stats10.as_view()),
    path('api/stats11/', views.stats11.as_view()),
    path('api/stats12/', views.stats12.as_view()),
    path('api/stats13/', views.stats13.as_view()),
]