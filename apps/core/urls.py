"""
Core URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('auth/login/', views.login, name='login'),
    path('auth/logout/', views.logout, name='logout'),
    
    # Health Check
    path('health/', views.health_check, name='health-check'),
    
    # Users
    path('users/', views.UserListCreateView.as_view(), name='user-list-create'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
    
    # Healthcare Facilities
    path('facilities/', views.HealthcareFacilityListCreateView.as_view(), name='facility-list-create'),
    path('facilities/<int:pk>/', views.HealthcareFacilityDetailView.as_view(), name='facility-detail'),
    
    # System Configuration
    path('config/', views.SystemConfigurationListCreateView.as_view(), name='config-list-create'),
    path('config/<int:pk>/', views.SystemConfigurationDetailView.as_view(), name='config-detail'),
    
    # Audit Logs
    path('audit-logs/', views.AuditLogListView.as_view(), name='audit-log-list'),
]













