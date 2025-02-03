"""
Appointment serializers.
"""
from rest_framework import serializers
from .models import (
    Appointment, AppointmentParticipant, AppointmentSlot,
    AppointmentReminder, AppointmentWaitlist, AppointmentSyncLog
)


class AppointmentSerializer(serializers.ModelSerializer):
    """Serializer for Appointment model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    practitioner_name = serializers.CharField(source='practitioner.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    is_past = serializers.ReadOnlyField()
    is_upcoming = serializers.ReadOnlyField()
    is_today = serializers.ReadOnlyField()
    
    class Meta:
        model = Appointment
        fields = [
            'id', 'fhir_id', 'appointment_id', 'status', 'appointment_type',
            'start_time', 'end_time', 'duration_minutes', 'patient', 'patient_name',
            'practitioner', 'practitioner_name', 'facility', 'facility_name',
            'patient_status', 'practitioner_status', 'description', 'comment',
            'priority', 'location_name', 'location_address', 'room_number',
            'is_telemedicine', 'telemedicine_url', 'is_recurring',
            'recurrence_pattern', 'recurrence_end_date', 'parent_appointment',
            'reminder_sent', 'reminder_sent_at', 'confirmation_sent',
            'confirmation_sent_at', 'is_active', 'is_past', 'is_upcoming',
            'is_today', 'created_at', 'updated_at', 'last_sync_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_sync_at']


class AppointmentParticipantSerializer(serializers.ModelSerializer):
    """Serializer for Appointment Participant model."""
    
    class Meta:
        model = AppointmentParticipant
        fields = [
            'id', 'participant_type', 'participant_id', 'participant_name',
            'status', 'is_required', 'is_optional', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class AppointmentSlotSerializer(serializers.ModelSerializer):
    """Serializer for Appointment Slot model."""
    practitioner_name = serializers.CharField(source='practitioner.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    is_fully_booked = serializers.ReadOnlyField()
    remaining_capacity = serializers.ReadOnlyField()
    
    class Meta:
        model = AppointmentSlot
        fields = [
            'id', 'facility', 'facility_name', 'practitioner', 'practitioner_name',
            'start_time', 'end_time', 'is_available', 'is_telemedicine',
            'appointment_types', 'max_patients', 'current_bookings',
            'is_fully_booked', 'remaining_capacity', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AppointmentReminderSerializer(serializers.ModelSerializer):
    """Serializer for Appointment Reminder model."""
    
    class Meta:
        model = AppointmentReminder
        fields = [
            'id', 'reminder_type', 'reminder_time', 'is_sent', 'sent_at',
            'message', 'recipient', 'status', 'error_message', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class AppointmentWaitlistSerializer(serializers.ModelSerializer):
    """Serializer for Appointment Waitlist model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    practitioner_name = serializers.CharField(source='practitioner.get_full_name', read_only=True)
    
    class Meta:
        model = AppointmentWaitlist
        fields = [
            'id', 'patient', 'patient_name', 'practitioner', 'practitioner_name',
            'preferred_start_time', 'preferred_end_time', 'appointment_type',
            'is_telemedicine', 'priority', 'status', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AppointmentSyncLogSerializer(serializers.ModelSerializer):
    """Serializer for Appointment Sync Log model."""
    
    class Meta:
        model = AppointmentSyncLog
        fields = [
            'id', 'sync_type', 'status', 'fhir_resource_id', 'fhir_version',
            'error_message', 'sync_data', 'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'started_at']
