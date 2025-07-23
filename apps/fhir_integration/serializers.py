"""
FHIR Integration serializers.
"""
from rest_framework import serializers
from .models import FhirConnection, SyncOperation, FhirResource, FhirErrorLog


class FhirConnectionSerializer(serializers.ModelSerializer):
    """Serializer for FHIR Connection model."""
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    
    class Meta:
        model = FhirConnection
        fields = [
            'id', 'facility', 'facility_name', 'base_url', 'client_id',
            'status', 'last_sync_at', 'sync_frequency_minutes',
            'is_auto_sync_enabled', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_sync_at']


class SyncOperationSerializer(serializers.ModelSerializer):
    """Serializer for Sync Operation model."""
    connection_name = serializers.CharField(source='connection.facility.name', read_only=True)
    duration_seconds = serializers.SerializerMethodField()
    
    class Meta:
        model = SyncOperation
        fields = [
            'id', 'connection', 'connection_name', 'operation_type', 'status',
            'started_at', 'completed_at', 'duration_seconds',
            'records_processed', 'records_successful', 'records_failed',
            'error_message', 'sync_parameters', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_duration_seconds(self, obj):
        """Calculate duration in seconds."""
        if obj.started_at and obj.completed_at:
            delta = obj.completed_at - obj.started_at
            return delta.total_seconds()
        return None


class FhirResourceSerializer(serializers.ModelSerializer):
    """Serializer for FHIR Resource model."""
    
    class Meta:
        model = FhirResource
        fields = [
            'id', 'resource_type', 'resource_id', 'version_id',
            'last_updated', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class FhirErrorLogSerializer(serializers.ModelSerializer):
    """Serializer for FHIR Error Log model."""
    connection_name = serializers.CharField(source='connection.facility.name', read_only=True)
    
    class Meta:
        model = FhirErrorLog
        fields = [
            'id', 'connection', 'connection_name', 'operation', 'error_code',
            'error_message', 'severity', 'resource_type', 'resource_id',
            'request_url', 'is_resolved', 'resolved_at', 'resolved_by',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']













