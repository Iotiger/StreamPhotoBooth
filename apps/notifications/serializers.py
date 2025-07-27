"""
Notification serializers.
"""
from rest_framework import serializers
from .models import (
    Notification, NotificationTemplate, NotificationPreference,
    NotificationQueue, NotificationLog
)


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    appointment_title = serializers.CharField(source='appointment.__str__', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'patient', 'patient_name', 'user', 'user_name', 'recipient_email',
            'recipient_phone', 'template', 'channel', 'subject', 'message',
            'priority', 'status', 'scheduled_at', 'sent_at', 'delivered_at',
            'appointment', 'appointment_title', 'error_message', 'retry_count',
            'max_retries', 'context_data', 'external_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationTemplateSerializer(serializers.ModelSerializer):
    """Serializer for Notification Template model."""
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'template_type', 'channel', 'subject', 'body_template',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for Notification Preference model."""
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = NotificationPreference
        fields = [
            'id', 'patient', 'patient_name', 'user', 'user_name', 'email_enabled',
            'sms_enabled', 'push_enabled', 'phone_enabled', 'quiet_hours_start',
            'quiet_hours_end', 'timezone', 'appointment_reminders',
            'appointment_confirmations', 'lab_results', 'prescription_updates',
            'general_announcements', 'reminder_advance_hours', 'max_notifications_per_day',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class NotificationQueueSerializer(serializers.ModelSerializer):
    """Serializer for Notification Queue model."""
    notification_subject = serializers.CharField(source='notification.subject', read_only=True)
    notification_recipient = serializers.SerializerMethodField()
    
    class Meta:
        model = NotificationQueue
        fields = [
            'id', 'notification', 'notification_subject', 'notification_recipient',
            'priority', 'status', 'scheduled_for', 'processing_started_at',
            'processing_completed_at', 'worker_id', 'error_message', 'retry_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_notification_recipient(self, obj):
        """Get notification recipient information."""
        notification = obj.notification
        if notification.patient:
            return notification.patient.full_name
        elif notification.user:
            return notification.user.get_full_name()
        elif notification.recipient_email:
            return notification.recipient_email
        elif notification.recipient_phone:
            return notification.recipient_phone
        return 'Unknown'


class NotificationLogSerializer(serializers.ModelSerializer):
    """Serializer for Notification Log model."""
    notification_subject = serializers.CharField(source='notification.subject', read_only=True)
    
    class Meta:
        model = NotificationLog
        fields = [
            'id', 'notification', 'notification_subject', 'status', 'attempt_number',
            'response_data', 'error_message', 'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']













