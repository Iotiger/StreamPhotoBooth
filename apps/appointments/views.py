"""
Appointment views.
"""
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db.models import Q
from datetime import datetime, timedelta

from .models import (
    Appointment, AppointmentParticipant, AppointmentSlot,
    AppointmentReminder, AppointmentWaitlist, AppointmentSyncLog
)
from .serializers import (
    AppointmentSerializer, AppointmentParticipantSerializer, AppointmentSlotSerializer,
    AppointmentReminderSerializer, AppointmentWaitlistSerializer, AppointmentSyncLogSerializer
)
from apps.fhir_integration.tasks import sync_appointments_from_emr


class AppointmentListCreateView(generics.ListCreateAPIView):
    """List and create appointments."""
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'appointment_type', 'is_telemedicine', 'patient', 'practitioner']
    ordering_fields = ['start_time', 'created_at']
    ordering = ['start_time']


class AppointmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an appointment."""
    queryset = Appointment.objects.all()
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]


class AppointmentSearchView(generics.ListAPIView):
    """Search appointments with advanced filters."""
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = Appointment.objects.all()
        
        # Search by patient name
        patient_name = self.request.query_params.get('patient_name', None)
        if patient_name:
            queryset = queryset.filter(
                Q(patient__first_name__icontains=patient_name) |
                Q(patient__last_name__icontains=patient_name)
            )
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        if start_date:
            queryset = queryset.filter(start_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(start_time__date__lte=end_date)
        
        # Filter by upcoming appointments
        upcoming = self.request.query_params.get('upcoming', None)
        if upcoming and upcoming.lower() == 'true':
            queryset = queryset.filter(start_time__gt=datetime.now())
        
        return queryset


class AppointmentParticipantListCreateView(generics.ListCreateAPIView):
    """List and create appointment participants."""
    serializer_class = AppointmentParticipantSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AppointmentParticipant.objects.filter(appointment_id=self.kwargs['appointment_pk'])


class AppointmentParticipantDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an appointment participant."""
    serializer_class = AppointmentParticipantSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AppointmentParticipant.objects.filter(appointment_id=self.kwargs['appointment_pk'])


class AppointmentSlotListCreateView(generics.ListCreateAPIView):
    """List and create appointment slots."""
    queryset = AppointmentSlot.objects.all()
    serializer_class = AppointmentSlotSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['facility', 'practitioner', 'is_available', 'is_telemedicine']


class AppointmentSlotDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an appointment slot."""
    queryset = AppointmentSlot.objects.all()
    serializer_class = AppointmentSlotSerializer
    permission_classes = [IsAuthenticated]


class AvailableSlotsView(generics.ListAPIView):
    """Get available appointment slots."""
    serializer_class = AppointmentSlotSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = AppointmentSlot.objects.filter(is_available=True)
        
        # Filter by practitioner
        practitioner = self.request.query_params.get('practitioner', None)
        if practitioner:
            queryset = queryset.filter(practitioner_id=practitioner)
        
        # Filter by facility
        facility = self.request.query_params.get('facility', None)
        if facility:
            queryset = queryset.filter(facility_id=facility)
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        if start_date:
            queryset = queryset.filter(start_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(start_time__date__lte=end_date)
        
        # Filter by appointment type
        appointment_type = self.request.query_params.get('appointment_type', None)
        if appointment_type:
            queryset = queryset.filter(appointment_types__contains=[appointment_type])
        
        return queryset


class AppointmentReminderListCreateView(generics.ListCreateAPIView):
    """List and create appointment reminders."""
    serializer_class = AppointmentReminderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AppointmentReminder.objects.filter(appointment_id=self.kwargs['appointment_pk'])


class AppointmentReminderDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an appointment reminder."""
    serializer_class = AppointmentReminderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AppointmentReminder.objects.filter(appointment_id=self.kwargs['appointment_pk'])


class AppointmentWaitlistListCreateView(generics.ListCreateAPIView):
    """List and create appointment waitlist entries."""
    queryset = AppointmentWaitlist.objects.all()
    serializer_class = AppointmentWaitlistSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['patient', 'practitioner', 'status', 'appointment_type']


class AppointmentWaitlistDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete an appointment waitlist entry."""
    queryset = AppointmentWaitlist.objects.all()
    serializer_class = AppointmentWaitlistSerializer
    permission_classes = [IsAuthenticated]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def trigger_appointment_sync(request, appointment_pk):
    """Trigger appointment synchronization."""
    appointment = get_object_or_404(Appointment, pk=appointment_pk)
    
    # Trigger async sync
    task = sync_appointments_from_emr.delay()
    
    return Response({
        'message': f'Appointment sync initiated for {appointment}',
        'task_id': task.id
    })


class AppointmentSyncLogListView(generics.ListAPIView):
    """List appointment sync logs."""
    serializer_class = AppointmentSyncLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AppointmentSyncLog.objects.filter(appointment_id=self.kwargs['appointment_pk'])
