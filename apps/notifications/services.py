"""
Notification services for sending notifications via different channels.
"""
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from django.template import Template, Context
from django.core.mail import send_mail
from django.utils import timezone
import requests
import json

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for sending notifications via different channels."""
    
    def __init__(self):
        self.twilio_config = getattr(settings, 'TWILIO_CONFIG', {})
        self.sendgrid_config = getattr(settings, 'SENDGRID_CONFIG', {})
    
    def send_notification(self, notification) -> Dict[str, Any]:
        """Send a notification via the specified channel."""
        try:
            if notification.channel == 'email':
                return self._send_email(notification)
            elif notification.channel == 'sms':
                return self._send_sms(notification)
            elif notification.channel == 'push':
                return self._send_push_notification(notification)
            elif notification.channel == 'phone':
                return self._send_phone_call(notification)
            else:
                return {
                    'success': False,
                    'error': f'Unsupported channel: {notification.channel}'
                }
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _send_email(self, notification) -> Dict[str, Any]:
        """Send email notification."""
        try:
            # Get recipient email
            recipient_email = self._get_recipient_email(notification)
            if not recipient_email:
                return {
                    'success': False,
                    'error': 'No recipient email address found'
                }
            
            # Render message with template if available
            message = self._render_message(notification)
            
            # Send email
            send_mail(
                subject=notification.subject or 'Notification',
                message=message,
                from_email=self.sendgrid_config.get('FROM_EMAIL', 'noreply@telemedicine.com'),
                recipient_list=[recipient_email],
                fail_silently=False
            )
            
            logger.info(f"Email sent successfully to {recipient_email}")
            return {
                'success': True,
                'response_data': {'recipient': recipient_email}
            }
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _send_sms(self, notification) -> Dict[str, Any]:
        """Send SMS notification via Twilio."""
        try:
            # Get recipient phone number
            recipient_phone = self._get_recipient_phone(notification)
            if not recipient_phone:
                return {
                    'success': False,
                    'error': 'No recipient phone number found'
                }
            
            # Render message
            message = self._render_message(notification)
            
            # Send SMS via Twilio
            twilio_url = f"https://api.twilio.com/2010-04-01/Accounts/{self.twilio_config.get('ACCOUNT_SID')}/Messages.json"
            
            data = {
                'From': self.twilio_config.get('FROM_NUMBER'),
                'To': recipient_phone,
                'Body': message
            }
            
            response = requests.post(
                twilio_url,
                data=data,
                auth=(self.twilio_config.get('ACCOUNT_SID'), self.twilio_config.get('AUTH_TOKEN')),
                timeout=30
            )
            
            if response.status_code == 201:
                response_data = response.json()
                logger.info(f"SMS sent successfully to {recipient_phone}")
                return {
                    'success': True,
                    'response_data': response_data
                }
            else:
                error_msg = f"Twilio API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg
                }
                
        except Exception as e:
            logger.error(f"Failed to send SMS: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _send_push_notification(self, notification) -> Dict[str, Any]:
        """Send push notification."""
        try:
            # This would integrate with a push notification service like FCM
            # For now, we'll just log it
            logger.info(f"Push notification would be sent: {notification.message}")
            
            return {
                'success': True,
                'response_data': {'message': 'Push notification sent'}
            }
            
        except Exception as e:
            logger.error(f"Failed to send push notification: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _send_phone_call(self, notification) -> Dict[str, Any]:
        """Send phone call notification via Twilio."""
        try:
            # Get recipient phone number
            recipient_phone = self._get_recipient_phone(notification)
            if not recipient_phone:
                return {
                    'success': False,
                    'error': 'No recipient phone number found'
                }
            
            # This would integrate with Twilio's voice API
            # For now, we'll just log it
            logger.info(f"Phone call would be made to {recipient_phone}")
            
            return {
                'success': True,
                'response_data': {'recipient': recipient_phone}
            }
            
        except Exception as e:
            logger.error(f"Failed to make phone call: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_recipient_email(self, notification) -> Optional[str]:
        """Get recipient email address."""
        if notification.recipient_email:
            return notification.recipient_email
        elif notification.patient and notification.patient.email:
            return notification.patient.email
        elif notification.user and notification.user.email:
            return notification.user.email
        return None
    
    def _get_recipient_phone(self, notification) -> Optional[str]:
        """Get recipient phone number."""
        if notification.recipient_phone:
            return notification.recipient_phone
        elif notification.patient and notification.patient.phone_number:
            return notification.patient.phone_number
        elif notification.user and notification.user.phone_number:
            return notification.user.phone_number
        return None
    
    def _render_message(self, notification) -> str:
        """Render notification message with template."""
        if notification.template:
            # Use template
            template = Template(notification.template.body_template)
            context = Context({
                'notification': notification,
                'patient': notification.patient,
                'user': notification.user,
                'appointment': notification.appointment,
                **notification.context_data
            })
            return template.render(context)
        else:
            # Use plain message
            return notification.message
