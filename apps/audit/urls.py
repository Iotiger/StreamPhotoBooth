"""
Audit URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Audit Logs
    path('logs/', views.AuditLogListView.as_view(), name='audit-log-list'),
    path('logs/<int:pk>/', views.AuditLogDetailView.as_view(), name='audit-log-detail'),
    
    # Audit Reports
    path('reports/activity/', views.activity_report, name='activity-report'),
    path('reports/compliance/', views.compliance_report, name='compliance-report'),
    path('reports/export/', views.export_audit_logs, name='export-audit-logs'),
]














