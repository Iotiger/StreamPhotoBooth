"""
Core views for the telemedicine EMR integration system.
"""
from rest_framework import status, generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db import connection
from django.core.cache import cache
from django.conf import settings
from datetime import datetime
import redis
import requests

from .models import User, HealthcareFacility, SystemConfiguration, AuditLog
from .serializers import (
    UserSerializer, UserCreateSerializer, LoginSerializer,
    HealthcareFacilitySerializer, SystemConfigurationSerializer,
    AuditLogSerializer, HealthCheckSerializer
)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login(request):
    """User login endpoint."""
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        
        # Log the login
        AuditLog.objects.create(
            user=user,
            action='LOGIN',
            resource_type='USER',
            resource_id=str(user.id),
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT')
        )
        
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data
        })
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout(request):
    """User logout endpoint."""
    try:
        refresh_token = request.data["refresh"]
        token = RefreshToken(refresh_token)
        token.blacklist()
        
        # Log the logout
        AuditLog.objects.create(
            user=request.user,
            action='LOGOUT',
            resource_type='USER',
            resource_id=str(request.user.id),
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT')
        )
        
        return Response({'message': 'Logout successful'})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def health_check(request):
    """System health check endpoint."""
    health_data = {
        'status': 'healthy',
        'timestamp': datetime.now(),
        'version': '1.0.0',
        'database': 'unknown',
        'redis': 'unknown',
        'fhir_connection': 'unknown'
    }
    
    # Check database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_data['database'] = 'connected'
    except Exception:
        health_data['database'] = 'disconnected'
        health_data['status'] = 'unhealthy'
    
    # Check Redis
    try:
        cache.get('health_check')
        health_data['redis'] = 'connected'
    except Exception:
        health_data['redis'] = 'disconnected'
        health_data['status'] = 'unhealthy'
    
    # Check FHIR connection
    try:
        fhir_url = settings.FHIR_CONFIG.get('BASE_URL')
        if fhir_url:
            response = requests.get(f"{fhir_url}/metadata", timeout=5)
            if response.status_code == 200:
                health_data['fhir_connection'] = 'connected'
            else:
                health_data['fhir_connection'] = 'error'
        else:
            health_data['fhir_connection'] = 'not_configured'
    except Exception:
        health_data['fhir_connection'] = 'disconnected'
    
    serializer = HealthCheckSerializer(health_data)
    return Response(serializer.data)


class UserListCreateView(generics.ListCreateAPIView):
    """List and create users."""
    queryset = User.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a user."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]


class HealthcareFacilityListCreateView(generics.ListCreateAPIView):
    """List and create healthcare facilities."""
    queryset = HealthcareFacility.objects.all()
    serializer_class = HealthcareFacilitySerializer
    permission_classes = [permissions.IsAuthenticated]


class HealthcareFacilityDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a healthcare facility."""
    queryset = HealthcareFacility.objects.all()
    serializer_class = HealthcareFacilitySerializer
    permission_classes = [permissions.IsAuthenticated]


class SystemConfigurationListCreateView(generics.ListCreateAPIView):
    """List and create system configurations."""
    queryset = SystemConfiguration.objects.all()
    serializer_class = SystemConfigurationSerializer
    permission_classes = [permissions.IsAuthenticated]


class SystemConfigurationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete system configuration."""
    queryset = SystemConfiguration.objects.all()
    serializer_class = SystemConfigurationSerializer
    permission_classes = [permissions.IsAuthenticated]


class AuditLogListView(generics.ListAPIView):
    """List audit logs."""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['user', 'action', 'resource_type', 'timestamp']
    search_fields = ['user__username', 'resource_id', 'details']
    ordering_fields = ['timestamp', 'action', 'resource_type']
    ordering = ['-timestamp']
