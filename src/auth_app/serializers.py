# auth_app/serializers.py

from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from django.contrib.auth import get_user_model
from rest_framework import serializers
from djoser.serializers import TokenCreateSerializer
from django.contrib.auth import authenticate

User = get_user_model()

class CustomUserCreateSerializer(BaseUserCreateSerializer):
    role = serializers.ChoiceField(choices=User.Role.choices, required=True)
    
    class Meta(BaseUserCreateSerializer.Meta):
        model = User
        fields = ('id', 'email', 'username', 'password', 'role')
    
    def validate_role(self, value):
        # Add any role-specific validation here
        if value not in User.Role.values:
            raise serializers.ValidationError("Invalid role")
        return value

    def validate_email(self, value):
        if self.instance:
            if User.objects.filter(email=value).exclude(pk=self.instance.pk).exists():
                raise serializers.ValidationError("A user with this email already exists.")
        else:
            if User.objects.filter(email=value).exists():
                raise serializers.ValidationError("A user with this email already exists.")
        return value


class CustomTokenCreateSerializer(TokenCreateSerializer):
    def validate(self, attrs):
        login = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(username=login, password=password)
        if user is None:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                user_obj = User.objects.get(email__iexact=login)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass

        if not user or not user.is_active:
            raise serializers.ValidationError("Invalid credentials")

        self.context['user'] = user
        return {}