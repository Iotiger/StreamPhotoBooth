"""
Clinical Data serializers.
"""
from rest_framework import serializers
from .models import (
    VitalSign, LabResult, Diagnosis, Medication, Procedure,
    ClinicalNote, ClinicalDataSyncLog
)


class VitalSignSerializer(serializers.ModelSerializer):
    """Serializer for Vital Sign model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    measured_by_name = serializers.CharField(source='measured_by.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    
    class Meta:
        model = VitalSign
        fields = [
            'id', 'patient', 'patient_name', 'vital_type', 'value', 'unit',
            'measurement_time', 'measured_by', 'measured_by_name', 'facility',
            'facility_name', 'notes', 'is_abnormal', 'reference_range',
            'device_used', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class LabResultSerializer(serializers.ModelSerializer):
    """Serializer for Lab Result model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    ordering_physician_name = serializers.CharField(source='ordering_physician.get_full_name', read_only=True)
    
    class Meta:
        model = LabResult
        fields = [
            'id', 'patient', 'patient_name', 'test_name', 'test_code', 'category',
            'status', 'result_value', 'result_unit', 'reference_range', 'is_abnormal',
            'interpretation', 'collection_time', 'result_time', 'reported_time',
            'ordering_physician', 'ordering_physician_name', 'performing_lab',
            'reporting_physician', 'notes', 'specimen_type', 'specimen_id',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DiagnosisSerializer(serializers.ModelSerializer):
    """Serializer for Diagnosis model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    diagnosing_physician_name = serializers.CharField(source='diagnosing_physician.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    
    class Meta:
        model = Diagnosis
        fields = [
            'id', 'patient', 'patient_name', 'diagnosis_code', 'diagnosis_name',
            'diagnosis_type', 'status', 'onset_date', 'resolution_date',
            'diagnosis_date', 'diagnosing_physician', 'diagnosing_physician_name',
            'facility', 'facility_name', 'notes', 'severity', 'laterality',
            'is_primary_cause', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MedicationSerializer(serializers.ModelSerializer):
    """Serializer for Medication model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    prescribing_physician_name = serializers.CharField(source='prescribing_physician.get_full_name', read_only=True)
    
    class Meta:
        model = Medication
        fields = [
            'id', 'patient', 'patient_name', 'medication_name', 'generic_name',
            'medication_code', 'status', 'dosage', 'dosage_unit', 'frequency',
            'route', 'quantity', 'start_date', 'end_date', 'prescribed_date',
            'prescribing_physician', 'prescribing_physician_name', 'pharmacy',
            'notes', 'indication', 'side_effects', 'is_prn', 'refills_remaining',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProcedureSerializer(serializers.ModelSerializer):
    """Serializer for Procedure model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    performing_physician_name = serializers.CharField(source='performing_physician.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    
    class Meta:
        model = Procedure
        fields = [
            'id', 'patient', 'patient_name', 'procedure_name', 'procedure_code',
            'category', 'status', 'procedure_date', 'duration_minutes',
            'performing_physician', 'performing_physician_name', 'facility',
            'facility_name', 'notes', 'indication', 'outcome', 'complications',
            'anesthesia_type', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ClinicalNoteSerializer(serializers.ModelSerializer):
    """Serializer for Clinical Note model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    facility_name = serializers.CharField(source='facility.name', read_only=True)
    
    class Meta:
        model = ClinicalNote
        fields = [
            'id', 'patient', 'patient_name', 'note_type', 'title', 'content',
            'note_date', 'author', 'author_name', 'facility', 'facility_name',
            'is_confidential', 'is_final', 'attachments', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ClinicalDataSyncLogSerializer(serializers.ModelSerializer):
    """Serializer for Clinical Data Sync Log model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    
    class Meta:
        model = ClinicalDataSyncLog
        fields = [
            'id', 'patient', 'patient_name', 'data_type', 'sync_type', 'status',
            'fhir_resource_id', 'fhir_version', 'error_message', 'sync_data',
            'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'started_at']
