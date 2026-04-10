from rest_framework import permissions
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

User = get_user_model()

class RolePermission(permissions.BasePermission):
    role = None

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", None) == self.role
        )
    
    def check(self, id):
        user = get_object_or_404(User.objects.all(), pk=id)
        return user.role == self.role

class IsReceptionist(RolePermission):
    role = User.Role.RECEPTIONIST

class IsClient(RolePermission):
    role = User.Role.CLIENT

class IsMaintenance_Worker(RolePermission):
    role = User.Role.MAINTENANCE_WORKER