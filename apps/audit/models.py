"""
Audit models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone
from apps.core.models import User


class AuditLog(models.Model):
    """Audit log model for tracking all system activities."""
    
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('READ', 'Read'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('SYNC', 'Synchronize'),
        ('EXPORT', 'Export'),
        ('IMPORT', 'Import'),
        ('ACCESS', 'Access'),
        ('MODIFY', 'Modify'),
    ]
    
    RESOURCE_CHOICES = [
        ('PATIENT', 'Patient'),
        ('APPOINTMENT', 'Appointment'),
        ('CLINICAL_DATA', 'Clinical Data'),
        ('USER', 'User'),
        ('SYSTEM', 'System'),
        ('FHIR', 'FHIR'),
        ('NOTIFICATION', 'Notification'),
        ('AUDIT', 'Audit'),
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
        db_table = 'audit_audit_log'
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'resource_type']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['resource_type', 'resource_id']),
        ]
    
    def __str__(self):
        user_name = self.user.get_full_name() if self.user else 'Anonymous'
        return f"{self.action} {self.resource_type} by {user_name} at {self.timestamp}"
