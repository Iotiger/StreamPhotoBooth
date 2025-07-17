"""
Core models for the telemedicine EMR integration system.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    """Extended user model with additional fields for healthcare providers."""
    
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('doctor', 'Doctor'),
        ('nurse', 'Nurse'),
        ('receptionist', 'Receptionist'),
        ('technician', 'Technician'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='doctor')
    employee_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    license_number = models.CharField(max_length=100, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    is_active_provider = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'


class HealthcareFacility(models.Model):
    """Represents a healthcare facility (hospital, clinic, etc.)."""
    
    name = models.CharField(max_length=200)
    facility_type = models.CharField(max_length=50)  # Hospital, Clinic, etc.
    fhir_endpoint = models.URLField(max_length=500)
    fhir_client_id = models.CharField(max_length=100)
    fhir_client_secret = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_healthcare_facility'
        verbose_name = 'Healthcare Facility'
        verbose_name_plural = 'Healthcare Facilities'
    
    def __str__(self):
        return self.name


class SystemConfiguration(models.Model):
    """System-wide configuration settings."""
    
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.TextField(blank=True)
    is_encrypted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'core_system_configuration'
        verbose_name = 'System Configuration'
        verbose_name_plural = 'System Configurations'
    
    def __str__(self):
        return f"{self.key}: {self.value[:50]}..."


class AuditLog(models.Model):
    """Base audit log model for tracking all system activities."""
    
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('READ', 'Read'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('SYNC', 'Synchronize'),
        ('EXPORT', 'Export'),
        ('IMPORT', 'Import'),
    ]
    
    RESOURCE_CHOICES = [
        ('PATIENT', 'Patient'),
        ('APPOINTMENT', 'Appointment'),
        ('CLINICAL_DATA', 'Clinical Data'),
        ('USER', 'User'),
        ('SYSTEM', 'System'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    resource_type = models.CharField(max_length=20, choices=RESOURCE_CHOICES)
    resource_id = models.CharField(max_length=100, null=True, blank=True)
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'core_audit_log'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'resource_type']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.action} {self.resource_type} by {self.user} at {self.timestamp}"













