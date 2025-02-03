"""
FHIR Integration models for managing EMR connections and sync operations.
"""
from django.db import models
from django.utils import timezone
from apps.core.models import HealthcareFacility


class FhirConnection(models.Model):
    """Represents a connection to a FHIR server."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('error', 'Error'),
        ('testing', 'Testing'),
    ]
    
    facility = models.OneToOneField(
        HealthcareFacility, 
        on_delete=models.CASCADE,
        related_name='fhir_connection'
    )
    base_url = models.URLField(max_length=500)
    client_id = models.CharField(max_length=100)
    client_secret = models.CharField(max_length=200)
    access_token = models.TextField(blank=True)
    refresh_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='testing')
    last_sync_at = models.DateTimeField(null=True, blank=True)
    sync_frequency_minutes = models.PositiveIntegerField(default=5)
    is_auto_sync_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'fhir_connection'
        verbose_name = 'FHIR Connection'
        verbose_name_plural = 'FHIR Connections'
    
    def __str__(self):
        return f"FHIR Connection - {self.facility.name}"


class SyncOperation(models.Model):
    """Tracks synchronization operations between EMR and local system."""
    
    OPERATION_TYPES = [
        ('PATIENT_SYNC', 'Patient Synchronization'),
        ('APPOINTMENT_SYNC', 'Appointment Synchronization'),
        ('CLINICAL_DATA_SYNC', 'Clinical Data Synchronization'),
        ('DOCUMENT_SYNC', 'Document Synchronization'),
        ('FULL_SYNC', 'Full Synchronization'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    connection = models.ForeignKey(FhirConnection, on_delete=models.CASCADE)
    operation_type = models.CharField(max_length=30, choices=OPERATION_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    records_processed = models.PositiveIntegerField(default=0)
    records_successful = models.PositiveIntegerField(default=0)
    records_failed = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    sync_parameters = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'fhir_sync_operation'
        verbose_name = 'Sync Operation'
        verbose_name_plural = 'Sync Operations'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.operation_type} - {self.status}"


class FhirResource(models.Model):
    """Stores FHIR resources for caching and reference."""
    
    RESOURCE_TYPES = [
        ('Patient', 'Patient'),
        ('Appointment', 'Appointment'),
        ('Observation', 'Observation'),
        ('DiagnosticReport', 'Diagnostic Report'),
        ('DocumentReference', 'Document Reference'),
        ('Encounter', 'Encounter'),
        ('Medication', 'Medication'),
        ('Procedure', 'Procedure'),
    ]
    
    resource_type = models.CharField(max_length=30, choices=RESOURCE_TYPES)
    resource_id = models.CharField(max_length=100)
    version_id = models.CharField(max_length=50, blank=True)
    last_updated = models.DateTimeField()
    raw_data = models.JSONField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'fhir_resource'
        verbose_name = 'FHIR Resource'
        verbose_name_plural = 'FHIR Resources'
        unique_together = ['resource_type', 'resource_id']
        indexes = [
            models.Index(fields=['resource_type', 'resource_id']),
            models.Index(fields=['last_updated']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.resource_type}/{self.resource_id}"


class FhirSubscription(models.Model):
    """Manages FHIR subscriptions for real-time updates."""
    
    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('active', 'Active'),
        ('error', 'Error'),
        ('off', 'Off'),
    ]
    
    connection = models.ForeignKey(FhirConnection, on_delete=models.CASCADE)
    subscription_id = models.CharField(max_length=100, unique=True)
    resource_type = models.CharField(max_length=30)
    criteria = models.TextField()  # FHIR search criteria
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    endpoint_url = models.URLField(max_length=500)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    error_count = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'fhir_subscription'
        verbose_name = 'FHIR Subscription'
        verbose_name_plural = 'FHIR Subscriptions'
    
    def __str__(self):
        return f"Subscription {self.subscription_id} - {self.resource_type}"


class FhirErrorLog(models.Model):
    """Logs FHIR API errors and issues."""
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    connection = models.ForeignKey(FhirConnection, on_delete=models.CASCADE, null=True, blank=True)
    operation = models.ForeignKey(SyncOperation, on_delete=models.CASCADE, null=True, blank=True)
    error_code = models.CharField(max_length=50, blank=True)
    error_message = models.TextField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    resource_type = models.CharField(max_length=30, blank=True)
    resource_id = models.CharField(max_length=100, blank=True)
    request_url = models.URLField(max_length=1000, blank=True)
    request_data = models.JSONField(null=True, blank=True)
    response_data = models.JSONField(null=True, blank=True)
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'fhir_error_log'
        verbose_name = 'FHIR Error Log'
        verbose_name_plural = 'FHIR Error Logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['severity', 'is_resolved']),
            models.Index(fields=['created_at']),
            models.Index(fields=['resource_type', 'resource_id']),
        ]
    
    def __str__(self):
        return f"FHIR Error - {self.error_code} - {self.created_at}"
