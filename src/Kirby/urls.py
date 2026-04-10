from django.contrib import admin
from django.urls import path, include
from debug_toolbar.toolbar import debug_toolbar_urls

urlpatterns = [
    path('admin/', admin.site.urls),
    path('ai/', include('ai.urls')),
    path('auth/', include('auth_app.urls')),  
    path('stats/', include('stats.urls')),  
] + debug_toolbar_urls()
