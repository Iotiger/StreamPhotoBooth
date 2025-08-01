"""
Patient serializers.
"""
from rest_framework import serializers
from .models import (
    Patient, PatientIdentifier, PatientContact, 
    PatientRelationship, PatientNote, PatientSyncLog
)


class PatientSerializer(serializers.ModelSerializer):
    """Serializer for Patient model."""
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    
    class Meta:
        model = Patient
        fields = [
            'id', 'fhir_id', 'mrn', 'first_name', 'last_name', 'middle_name',
            'prefix', 'suffix', 'full_name', 'gender', 'birth_date', 'age',
            'marital_status', 'race', 'ethnicity', 'language', 'phone_number',
            'email', 'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country', 'emergency_contact_name',
            'emergency_contact_phone', 'emergency_contact_relationship',
            'primary_care_physician', 'insurance_provider',
            'insurance_policy_number', 'allergies', 'medical_conditions',
            'medications', 'is_active', 'is_deceased', 'deceased_date',
            'created_at', 'updated_at', 'last_sync_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_sync_at']


class PatientIdentifierSerializer(serializers.ModelSerializer):
    """Serializer for Patient Identifier model."""
    
    class Meta:
        model = PatientIdentifier
        fields = [
            'id', 'identifier_type', 'value', 'system', 'use', 'is_active',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PatientContactSerializer(serializers.ModelSerializer):
    """Serializer for Patient Contact model."""
    
    class Meta:
        model = PatientContact
        fields = [
            'id', 'contact_type', 'contact_use', 'value', 'is_preferred',
            'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PatientRelationshipSerializer(serializers.ModelSerializer):
    """Serializer for Patient Relationship model."""
    related_patient_name = serializers.CharField(source='related_patient.full_name', read_only=True)
    
    class Meta:
        model = PatientRelationship
        fields = [
            'id', 'related_patient', 'related_patient_name', 'relationship_type',
            'related_person_name', 'related_person_phone', 'is_emergency_contact',
            'is_guardian', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PatientNoteSerializer(serializers.ModelSerializer):
    """Serializer for Patient Note model."""
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    
    class Meta:
        model = PatientNote
        fields = [
            'id', 'note_type', 'title', 'content', 'author', 'author_name',
            'is_private', 'is_archived', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PatientSyncLogSerializer(serializers.ModelSerializer):
    """Serializer for Patient Sync Log model."""
    
    class Meta:
        model = PatientSyncLog
        fields = [
            'id', 'sync_type', 'status', 'fhir_resource_id', 'fhir_version',
            'error_message', 'sync_data', 'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'started_at']













