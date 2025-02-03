"""
Clinical Data views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .models import (
    VitalSign, LabResult, Diagnosis, Medication, Procedure,
    ClinicalNote, ClinicalDataSyncLog
)
from .serializers import (
    VitalSignSerializer, LabResultSerializer, DiagnosisSerializer,
    MedicationSerializer, ProcedureSerializer, ClinicalNoteSerializer,
    ClinicalDataSyncLogSerializer
)
from apps.fhir_integration.tasks import sync_clinical_data_from_emr


class VitalSignListCreateView(generics.ListCreateAPIView):
    """List and create vital signs."""
    queryset = VitalSign.objects.all()
    serializer_class = VitalSignSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'vital_type', 'is_abnormal', 'facility']
    ordering_fields = ['measurement_time', 'created_at']
    ordering = ['-measurement_time']


class VitalSignDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a vital sign."""
    queryset = VitalSign.objects.all()
    serializer_class = VitalSignSerializer
    permission_classes = [IsAuthenticated]


class LabResultListCreateView(generics.ListCreateAPIView):
    """List and create lab results."""
    queryset = LabResult.objects.all()
    serializer_class = LabResultSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'test_name', 'category', 'status', 'is_abnormal']
    search_fields = ['test_name', 'test_code']
    ordering_fields = ['result_time', 'created_at']
    ordering = ['-result_time']


class LabResultDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a lab result."""
    queryset = LabResult.objects.all()
    serializer_class = LabResultSerializer
    permission_classes = [IsAuthenticated]


class DiagnosisListCreateView(generics.ListCreateAPIView):
    """List and create diagnoses."""
    queryset = Diagnosis.objects.all()
    serializer_class = DiagnosisSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'diagnosis_type', 'status', 'facility']
    search_fields = ['diagnosis_name', 'diagnosis_code']
    ordering_fields = ['diagnosis_date', 'created_at']
    ordering = ['-diagnosis_date']


class DiagnosisDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a diagnosis."""
    queryset = Diagnosis.objects.all()
    serializer_class = DiagnosisSerializer
    permission_classes = [IsAuthenticated]


class MedicationListCreateView(generics.ListCreateAPIView):
    """List and create medications."""
    queryset = Medication.objects.all()
    serializer_class = MedicationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'status', 'route', 'is_prn']
    search_fields = ['medication_name', 'generic_name', 'medication_code']
    ordering_fields = ['prescribed_date', 'created_at']
    ordering = ['-prescribed_date']


class MedicationDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a medication."""
    queryset = Medication.objects.all()
    serializer_class = MedicationSerializer
    permission_classes = [IsAuthenticated]


class ProcedureListCreateView(generics.ListCreateAPIView):
    """List and create procedures."""
    queryset = Procedure.objects.all()
    serializer_class = ProcedureSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'category', 'status', 'facility']
    search_fields = ['procedure_name', 'procedure_code']
    ordering_fields = ['procedure_date', 'created_at']
    ordering = ['-procedure_date']


class ProcedureDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a procedure."""
    queryset = Procedure.objects.all()
    serializer_class = ProcedureSerializer
    permission_classes = [IsAuthenticated]


class ClinicalNoteListCreateView(generics.ListCreateAPIView):
    """List and create clinical notes."""
    queryset = ClinicalNote.objects.all()
    serializer_class = ClinicalNoteSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'note_type', 'author', 'facility', 'is_final']
    search_fields = ['title', 'content']
    ordering_fields = ['note_date', 'created_at']
    ordering = ['-note_date']


class ClinicalNoteDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a clinical note."""
    queryset = ClinicalNote.objects.all()
    serializer_class = ClinicalNoteSerializer
    permission_classes = [IsAuthenticated]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_clinical_data_sync(request):
    """Trigger clinical data synchronization."""
    # Trigger async sync
    task = sync_clinical_data_from_emr.delay()
    
    return Response({
        'message': 'Clinical data sync initiated',
        'task_id': task.id
    })


class ClinicalDataSyncLogListView(generics.ListAPIView):
    """List clinical data sync logs."""
    queryset = ClinicalDataSyncLog.objects.all()
    serializer_class = ClinicalDataSyncLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'data_type', 'sync_type', 'status']
    ordering_fields = ['started_at']
    ordering = ['-started_at']
