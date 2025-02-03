"""
Monitoring URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # System Metrics
    path('metrics/', views.system_metrics, name='system-metrics'),
    path('health/', views.health_check, name='health-check'),
    
    # Performance Metrics
    path('performance/', views.performance_metrics, name='performance-metrics'),
    path('sync-status/', views.sync_status, name='sync-status'),
    
    # Error Monitoring
    path('errors/', views.error_summary, name='error-summary'),
    path('alerts/', views.active_alerts, name='active-alerts'),
]
