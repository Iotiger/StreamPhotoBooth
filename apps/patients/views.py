"""
Patient views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import (
    Patient, PatientIdentifier, PatientContact, 
    PatientRelationship, PatientNote, PatientSyncLog
)
from .serializers import (
    PatientSerializer, PatientIdentifierSerializer, PatientContactSerializer,
    PatientRelationshipSerializer, PatientNoteSerializer, PatientSyncLogSerializer
)
from apps.fhir_integration.tasks import sync_patients_from_emr


class PatientListCreateView(generics.ListCreateAPIView):
    """List and create patients."""
    queryset = Patient.objects.all()
    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['gender', 'is_active', 'is_deceased']
    search_fields = ['first_name', 'last_name', 'mrn', 'email']
    ordering_fields = ['last_name', 'first_name', 'created_at', 'birth_date']
    ordering = ['last_name', 'first_name']


class PatientDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a patient."""
    queryset = Patient.objects.all()
    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]


class PatientSearchView(generics.ListAPIView):
    """Search patients with advanced filters."""
    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Patient.objects.all()
        
        # Search by name
        name = self.request.query_params.get('name', None)
        if name:
            queryset = queryset.filter(
                Q(first_name__icontains=name) | 
                Q(last_name__icontains=name) |
                Q(mrn__icontains=name)
            )
        
        # Filter by age range
        min_age = self.request.query_params.get('min_age', None)
        max_age = self.request.query_params.get('max_age', None)
        if min_age or max_age:
            from datetime import date
            today = date.today()
            if min_age:
                max_birth_date = today.replace(year=today.year - int(min_age))
                queryset = queryset.filter(birth_date__lte=max_birth_date)
            if max_age:
                min_birth_date = today.replace(year=today.year - int(max_age))
                queryset = queryset.filter(birth_date__gte=min_birth_date)
        
        return queryset


class PatientIdentifierListCreateView(generics.ListCreateAPIView):
    """List and create patient identifiers."""
    serializer_class = PatientIdentifierSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientIdentifier.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientIdentifierDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a patient identifier."""
    serializer_class = PatientIdentifierSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientIdentifier.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientContactListCreateView(generics.ListCreateAPIView):
    """List and create patient contacts."""
    serializer_class = PatientContactSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientContact.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientContactDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a patient contact."""
    serializer_class = PatientContactSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientContact.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientRelationshipListCreateView(generics.ListCreateAPIView):
    """List and create patient relationships."""
    serializer_class = PatientRelationshipSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientRelationship.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientRelationshipDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a patient relationship."""
    serializer_class = PatientRelationshipSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientRelationship.objects.filter(patient_id=self.kwargs['patient_pk'])


class PatientNoteListCreateView(generics.ListCreateAPIView):
    """List and create patient notes."""
    serializer_class = PatientNoteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientNote.objects.filter(patient_id=self.kwargs['patient_pk'])
    
    def perform_create(self, serializer):
        serializer.save(patient_id=self.kwargs['patient_pk'], author=self.request.user)


class PatientNoteDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a patient note."""
    serializer_class = PatientNoteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientNote.objects.filter(patient_id=self.kwargs['patient_pk'])


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_patient_sync(request, patient_pk):
    """Trigger patient synchronization."""
    patient = get_object_or_404(Patient, pk=patient_pk)
    
    # Trigger async sync
    task = sync_patients_from_emr.delay()
    
    return Response({
        'message': f'Patient sync initiated for {patient.full_name}',
        'task_id': task.id
    })


class PatientSyncLogListView(generics.ListAPIView):
    """List patient sync logs."""
    serializer_class = PatientSyncLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return PatientSyncLog.objects.filter(patient_id=self.kwargs['patient_pk'])













