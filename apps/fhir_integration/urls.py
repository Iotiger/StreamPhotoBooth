"""
FHIR Integration URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # FHIR Connections
    path('connections/', views.FhirConnectionListCreateView.as_view(), name='fhir-connection-list'),
    path('connections/<int:pk>/', views.FhirConnectionDetailView.as_view(), name='fhir-connection-detail'),
    path('connections/<int:pk>/test/', views.test_fhir_connection, name='fhir-connection-test'),
    
    # Sync Operations
    path('sync-operations/', views.SyncOperationListView.as_view(), name='sync-operation-list'),
    path('sync-operations/<int:pk>/', views.SyncOperationDetailView.as_view(), name='sync-operation-detail'),
    
    # FHIR Resources
    path('resources/', views.FhirResourceListView.as_view(), name='fhir-resource-list'),
    path('resources/<int:pk>/', views.FhirResourceDetailView.as_view(), name='fhir-resource-detail'),
    
    # Manual Sync Triggers
    path('sync/patients/', views.trigger_patient_sync, name='trigger-patient-sync'),
    path('sync/appointments/', views.trigger_appointment_sync, name='trigger-appointment-sync'),
    path('sync/clinical-data/', views.trigger_clinical_data_sync, name='trigger-clinical-data-sync'),
    
    # Error Logs
    path('error-logs/', views.FhirErrorLogListView.as_view(), name='fhir-error-log-list'),
    path('error-logs/<int:pk>/', views.FhirErrorLogDetailView.as_view(), name='fhir-error-log-detail'),
]













