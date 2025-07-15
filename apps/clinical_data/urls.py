"""
Clinical Data URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Vital Signs
    path('vital-signs/', views.VitalSignListCreateView.as_view(), name='vital-sign-list'),
    path('vital-signs/<int:pk>/', views.VitalSignDetailView.as_view(), name='vital-sign-detail'),
    
    # Lab Results
    path('lab-results/', views.LabResultListCreateView.as_view(), name='lab-result-list'),
    path('lab-results/<int:pk>/', views.LabResultDetailView.as_view(), name='lab-result-detail'),
    
    # Diagnoses
    path('diagnoses/', views.DiagnosisListCreateView.as_view(), name='diagnosis-list'),
    path('diagnoses/<int:pk>/', views.DiagnosisDetailView.as_view(), name='diagnosis-detail'),
    
    # Medications
    path('medications/', views.MedicationListCreateView.as_view(), name='medication-list'),
    path('medications/<int:pk>/', views.MedicationDetailView.as_view(), name='medication-detail'),
    
    # Procedures
    path('procedures/', views.ProcedureListCreateView.as_view(), name='procedure-list'),
    path('procedures/<int:pk>/', views.ProcedureDetailView.as_view(), name='procedure-detail'),
    
    # Clinical Notes
    path('notes/', views.ClinicalNoteListCreateView.as_view(), name='clinical-note-list'),
    path('notes/<int:pk>/', views.ClinicalNoteDetailView.as_view(), name='clinical-note-detail'),
    
    # Sync Operations
    path('sync/', views.trigger_clinical_data_sync, name='trigger-clinical-data-sync'),
    path('sync-logs/', views.ClinicalDataSyncLogListView.as_view(), name='clinical-data-sync-log-list'),
]













