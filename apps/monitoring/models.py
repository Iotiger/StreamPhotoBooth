"""
Monitoring models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone


class SystemMetric(models.Model):
    """System performance metrics."""
    
    METRIC_TYPES = [
        ('cpu_usage', 'CPU Usage'),
        ('memory_usage', 'Memory Usage'),
        ('disk_usage', 'Disk Usage'),
        ('database_connections', 'Database Connections'),
        ('sync_performance', 'Sync Performance'),
        ('api_response_time', 'API Response Time'),
        ('error_rate', 'Error Rate'),
    ]
    
    metric_type = models.CharField(max_length=30, choices=METRIC_TYPES)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, blank=True)
    metadata = models.JSONField(default=dict)
    timestamp = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'monitoring_system_metric'
        verbose_name = 'System Metric'
        verbose_name_plural = 'System Metrics'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['metric_type', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.get_metric_type_display()}: {self.value} {self.unit}"


class Alert(models.Model):
    """System alerts and notifications."""
    
    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('resolved', 'Resolved'),
        ('acknowledged', 'Acknowledged'),
        ('suppressed', 'Suppressed'),
    ]
    
    alert_type = models.CharField(max_length=50)
    severity = models.CharField(max_length=10, choices=SEVERITY_LEVELS)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    title = models.CharField(max_length=200)
    description = models.TextField()
    resource_type = models.CharField(max_length=50, blank=True)
    resource_id = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.CharField(max_length=100, blank=True)
    
    class Meta:
        db_table = 'monitoring_alert'
        verbose_name = 'Alert'
        verbose_name_plural = 'Alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['created_at']),
            models.Index(fields=['alert_type']),
        ]
    
    def __str__(self):
        return f"{self.get_severity_display()} Alert: {self.title}"


class HealthCheck(models.Model):
    """Health check results."""
    
    STATUS_CHOICES = [
        ('healthy', 'Healthy'),
        ('warning', 'Warning'),
        ('unhealthy', 'Unhealthy'),
    ]
    
    check_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    response_time_ms = models.PositiveIntegerField(null=True, blank=True)
    details = models.JSONField(default=dict)
    error_message = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'monitoring_health_check'
        verbose_name = 'Health Check'
        verbose_name_plural = 'Health Checks'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['check_name', 'timestamp']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.check_name}: {self.get_status_display()}"













