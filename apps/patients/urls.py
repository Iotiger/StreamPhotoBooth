"""
Patients URL configuration.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Patients
    path('', views.PatientListCreateView.as_view(), name='patient-list'),
    path('<int:pk>/', views.PatientDetailView.as_view(), name='patient-detail'),
    path('search/', views.PatientSearchView.as_view(), name='patient-search'),
    
    # Patient Identifiers
    path('<int:patient_pk>/identifiers/', views.PatientIdentifierListCreateView.as_view(), name='patient-identifier-list'),
    path('<int:patient_pk>/identifiers/<int:pk>/', views.PatientIdentifierDetailView.as_view(), name='patient-identifier-detail'),
    
    # Patient Contacts
    path('<int:patient_pk>/contacts/', views.PatientContactListCreateView.as_view(), name='patient-contact-list'),
    path('<int:patient_pk>/contacts/<int:pk>/', views.PatientContactDetailView.as_view(), name='patient-contact-detail'),
    
    # Patient Relationships
    path('<int:patient_pk>/relationships/', views.PatientRelationshipListCreateView.as_view(), name='patient-relationship-list'),
    path('<int:patient_pk>/relationships/<int:pk>/', views.PatientRelationshipDetailView.as_view(), name='patient-relationship-detail'),
    
    # Patient Notes
    path('<int:patient_pk>/notes/', views.PatientNoteListCreateView.as_view(), name='patient-note-list'),
    path('<int:patient_pk>/notes/<int:pk>/', views.PatientNoteDetailView.as_view(), name='patient-note-detail'),
    
    # Sync Operations
    path('<int:patient_pk>/sync/', views.trigger_patient_sync, name='trigger-patient-sync'),
    path('<int:patient_pk>/sync-logs/', views.PatientSyncLogListView.as_view(), name='patient-sync-log-list'),
]
