"""
FHIR Integration views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .models import FhirConnection, SyncOperation, FhirResource, FhirErrorLog
from .serializers import (
    FhirConnectionSerializer, SyncOperationSerializer, 
    FhirResourceSerializer, FhirErrorLogSerializer
)
from .tasks import (
    sync_patients_from_emr, sync_appointments_from_emr, 
    sync_clinical_data_from_emr, test_fhir_connection
)


class FhirConnectionListCreateView(generics.ListCreateAPIView):
    """List and create FHIR connections."""
    queryset = FhirConnection.objects.all()
    serializer_class = FhirConnectionSerializer
    permission_classes = [IsAuthenticated]


class FhirConnectionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a FHIR connection."""
    queryset = FhirConnection.objects.all()
    serializer_class = FhirConnectionSerializer
    permission_classes = [IsAuthenticated]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_fhir_connection(request, pk):
    """Test FHIR connection."""
    connection = get_object_or_404(FhirConnection, pk=pk)
    
    # Trigger async test
    task = test_fhir_connection.delay(connection.id)
    
    return Response({
        'message': 'FHIR connection test initiated',
        'task_id': task.id
    })


class SyncOperationListView(generics.ListAPIView):
    """List sync operations."""
    queryset = SyncOperation.objects.all()
    serializer_class = SyncOperationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['connection', 'operation_type', 'status']
    ordering_fields = ['started_at', 'completed_at']
    ordering = ['-started_at']


class SyncOperationDetailView(generics.RetrieveAPIView):
    """Retrieve sync operation details."""
    queryset = SyncOperation.objects.all()
    serializer_class = SyncOperationSerializer
    permission_classes = [IsAuthenticated]


class FhirResourceListView(generics.ListAPIView):
    """List FHIR resources."""
    queryset = FhirResource.objects.all()
    serializer_class = FhirResourceSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['resource_type', 'is_active']
    search_fields = ['resource_id']
    ordering_fields = ['last_updated', 'created_at']
    ordering = ['-last_updated']


class FhirResourceDetailView(generics.RetrieveAPIView):
    """Retrieve FHIR resource details."""
    queryset = FhirResource.objects.all()
    serializer_class = FhirResourceSerializer
    permission_classes = [IsAuthenticated]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_patient_sync(request):
    """Trigger patient synchronization."""
    connection_id = request.data.get('connection_id')
    
    task = sync_patients_from_emr.delay(connection_id)
    
    return Response({
        'message': 'Patient sync initiated',
        'task_id': task.id
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_appointment_sync(request):
    """Trigger appointment synchronization."""
    connection_id = request.data.get('connection_id')
    
    task = sync_appointments_from_emr.delay(connection_id)
    
    return Response({
        'message': 'Appointment sync initiated',
        'task_id': task.id
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_clinical_data_sync(request):
    """Trigger clinical data synchronization."""
    connection_id = request.data.get('connection_id')
    
    task = sync_clinical_data_from_emr.delay(connection_id)
    
    return Response({
        'message': 'Clinical data sync initiated',
        'task_id': task.id
    })


class FhirErrorLogListView(generics.ListAPIView):
    """List FHIR error logs."""
    queryset = FhirErrorLog.objects.all()
    serializer_class = FhirErrorLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['connection', 'severity', 'is_resolved']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class FhirErrorLogDetailView(generics.RetrieveAPIView):
    """Retrieve FHIR error log details."""
    queryset = FhirErrorLog.objects.all()
    serializer_class = FhirErrorLogSerializer
    permission_classes = [IsAuthenticated]
