"""
Notification models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone
from apps.core.models import User
from apps.patients.models import Patient
from apps.appointments.models import Appointment


class NotificationTemplate(models.Model):
    """Templates for different types of notifications."""
    
    TEMPLATE_TYPES = [
        ('appointment_reminder', 'Appointment Reminder'),
        ('appointment_confirmation', 'Appointment Confirmation'),
        ('appointment_cancellation', 'Appointment Cancellation'),
        ('appointment_reschedule', 'Appointment Reschedule'),
        ('lab_result_ready', 'Lab Result Ready'),
        ('prescription_ready', 'Prescription Ready'),
        ('telemedicine_link', 'Telemedicine Link'),
        ('general', 'General'),
    ]
    
    CHANNELS = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
        ('phone', 'Phone Call'),
    ]
    
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=30, choices=TEMPLATE_TYPES)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    subject = models.CharField(max_length=200, blank=True)
    body_template = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notifications_notification_template'
        verbose_name = 'Notification Template'
        verbose_name_plural = 'Notification Templates'
        unique_together = ['template_type', 'channel']
    
    def __str__(self):
        return f"{self.name} ({self.get_channel_display()})"


class Notification(models.Model):
    """Individual notifications sent to patients or users."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    CHANNELS = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
        ('phone', 'Phone Call'),
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    # Recipients
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=20, blank=True)
    
    # Notification Details
    template = models.ForeignKey(NotificationTemplate, on_delete=models.CASCADE, null=True, blank=True)
    channel = models.CharField(max_length=20, choices=CHANNELS)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_LEVELS, default='normal')
    
    # Status and Timing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Related Objects
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    
    # Error Handling
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)
    
    # Additional Data
    context_data = models.JSONField(default=dict, help_text="Additional context data for template rendering")
    external_id = models.CharField(max_length=100, blank=True, help_text="External service ID (Twilio, SendGrid, etc.)")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notifications_notification'
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['channel']),
            models.Index(fields=['priority']),
        ]
    
    def __str__(self):
        recipient = self.patient.full_name if self.patient else self.user.get_full_name() if self.user else self.recipient_email
        return f"{recipient} - {self.get_channel_display()} - {self.status}"


class NotificationPreference(models.Model):
    """User notification preferences."""
    
    CHANNELS = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
        ('phone', 'Phone Call'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='notification_preferences', null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notification_preferences', null=True, blank=True)
    
    # Channel Preferences
    email_enabled = models.BooleanField(default=True)
    sms_enabled = models.BooleanField(default=True)
    push_enabled = models.BooleanField(default=True)
    phone_enabled = models.BooleanField(default=False)
    
    # Timing Preferences
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)
    timezone = models.CharField(max_length=50, default='UTC')
    
    # Content Preferences
    appointment_reminders = models.BooleanField(default=True)
    appointment_confirmations = models.BooleanField(default=True)
    lab_results = models.BooleanField(default=True)
    prescription_updates = models.BooleanField(default=True)
    general_announcements = models.BooleanField(default=True)
    
    # Advanced Settings
    reminder_advance_hours = models.PositiveIntegerField(default=24, help_text="Hours in advance to send reminders")
    max_notifications_per_day = models.PositiveIntegerField(default=10)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notifications_notification_preference'
        verbose_name = 'Notification Preference'
        verbose_name_plural = 'Notification Preferences'
        unique_together = [
            ['patient'],
            ['user']
        ]
    
    def __str__(self):
        if self.patient:
            return f"{self.patient.full_name} - Notification Preferences"
        return f"{self.user.get_full_name()} - Notification Preferences"


class NotificationLog(models.Model):
    """Log of notification delivery attempts and results."""
    
    STATUS_CHOICES = [
        ('attempted', 'Attempted'),
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
        ('bounced', 'Bounced'),
        ('complained', 'Complained'),
        ('unsubscribed', 'Unsubscribed'),
    ]
    
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name='logs')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    attempt_number = models.PositiveIntegerField(default=1)
    response_data = models.JSONField(default=dict, help_text="Response from external service")
    error_message = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications_notification_log'
        verbose_name = 'Notification Log'
        verbose_name_plural = 'Notification Logs'
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.notification} - {self.status} - Attempt {self.attempt_number}"


class NotificationQueue(models.Model):
    """Queue for managing notification delivery."""
    
    PRIORITY_LEVELS = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('queued', 'Queued'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    notification = models.OneToOneField(Notification, on_delete=models.CASCADE, related_name='queue_entry')
    priority = models.CharField(max_length=10, choices=PRIORITY_LEVELS, default='normal')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='queued')
    scheduled_for = models.DateTimeField()
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)
    worker_id = models.CharField(max_length=100, blank=True)
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'notifications_notification_queue'
        verbose_name = 'Notification Queue Entry'
        verbose_name_plural = 'Notification Queue Entries'
        ordering = ['priority', 'scheduled_for']
        indexes = [
            models.Index(fields=['status', 'scheduled_for']),
            models.Index(fields=['priority']),
        ]
    
    def __str__(self):
        return f"{self.notification} - {self.status} - {self.scheduled_for}"
