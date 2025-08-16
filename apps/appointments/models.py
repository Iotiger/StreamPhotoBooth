"""
Appointment models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.core.models import User, HealthcareFacility
from apps.patients.models import Patient


class Appointment(models.Model):
    """Appointment model representing a scheduled appointment."""
    
    STATUS_CHOICES = [
        ('proposed', 'Proposed'),
        ('pending', 'Pending'),
        ('booked', 'Booked'),
        ('arrived', 'Arrived'),
        ('fulfilled', 'Fulfilled'),
        ('cancelled', 'Cancelled'),
        ('noshow', 'No Show'),
        ('entered-in-error', 'Entered in Error'),
        ('checked-in', 'Checked In'),
        ('waitlist', 'Waitlist'),
    ]
    
    PARTICIPANT_STATUS_CHOICES = [
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('tentative', 'Tentative'),
        ('needs-action', 'Needs Action'),
    ]
    
    APPOINTMENT_TYPES = [
        ('consultation', 'Consultation'),
        ('follow_up', 'Follow-up'),
        ('initial_visit', 'Initial Visit'),
        ('emergency', 'Emergency'),
        ('routine', 'Routine'),
        ('telemedicine', 'Telemedicine'),
        ('in_person', 'In-Person'),
        ('procedure', 'Procedure'),
        ('screening', 'Screening'),
        ('other', 'Other'),
    ]
    
    # Basic Information
    fhir_id = models.CharField(max_length=100, unique=True, help_text="FHIR Appointment ID")
    appointment_id = models.CharField(max_length=50, unique=True, help_text="Internal appointment ID")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='proposed')
    appointment_type = models.CharField(max_length=20, choices=APPOINTMENT_TYPES, default='consultation')
    
    # Scheduling
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(5), MaxValueValidator(480)],
        help_text="Duration in minutes (5-480)"
    )
    
    # Participants
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    practitioner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='appointments')
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Patient participant status
    patient_status = models.CharField(max_length=20, choices=PARTICIPANT_STATUS_CHOICES, default='accepted')
    practitioner_status = models.CharField(max_length=20, choices=PARTICIPANT_STATUS_CHOICES, default='accepted')
    
    # Appointment Details
    description = models.TextField(blank=True)
    comment = models.TextField(blank=True)
    priority = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Priority level (1-5, 5 being highest)"
    )
    
    # Location Information
    location_name = models.CharField(max_length=200, blank=True)
    location_address = models.TextField(blank=True)
    room_number = models.CharField(max_length=50, blank=True)
    is_telemedicine = models.BooleanField(default=False)
    telemedicine_url = models.URLField(max_length=500, blank=True)
    
    # Recurrence
    is_recurring = models.BooleanField(default=False)
    recurrence_pattern = models.CharField(max_length=50, blank=True)  # daily, weekly, monthly
    recurrence_end_date = models.DateTimeField(null=True, blank=True)
    parent_appointment = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='recurring_appointments')
    
    # Notifications
    reminder_sent = models.BooleanField(default=False)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    confirmation_sent = models.BooleanField(default=False)
    confirmation_sent_at = models.DateTimeField(null=True, blank=True)
    
    # System Information
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    
    # FHIR Integration
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict, help_text="Raw FHIR Appointment resource data")
    
    class Meta:
        db_table = 'appointments_appointment'
        verbose_name = 'Appointment'
        verbose_name_plural = 'Appointments'
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['fhir_id']),
            models.Index(fields=['appointment_id']),
            models.Index(fields=['patient', 'start_time']),
            models.Index(fields=['practitioner', 'start_time']),
            models.Index(fields=['status']),
            models.Index(fields=['start_time']),
            models.Index(fields=['is_telemedicine']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_past(self):
        """Check if appointment is in the past."""
        return self.end_time < timezone.now()
    
    @property
    def is_upcoming(self):
        """Check if appointment is upcoming."""
        return self.start_time > timezone.now()
    
    @property
    def is_today(self):
        """Check if appointment is today."""
        today = timezone.now().date()
        return self.start_time.date() == today
    
    def save(self, *args, **kwargs):
        """Override save to calculate duration if not provided."""
        if not self.duration_minutes and self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            self.duration_minutes = int(delta.total_seconds() / 60)
        super().save(*args, **kwargs)


class AppointmentParticipant(models.Model):
    """Additional participants in an appointment."""
    
    PARTICIPANT_TYPES = [
        ('practitioner', 'Practitioner'),
        ('patient', 'Patient'),
        ('location', 'Location'),
        ('device', 'Device'),
        ('healthcare_service', 'Healthcare Service'),
        ('related_person', 'Related Person'),
    ]
    
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='participants')
    participant_type = models.CharField(max_length=30, choices=PARTICIPANT_TYPES)
    participant_id = models.CharField(max_length=100, help_text="ID of the participant")
    participant_name = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=Appointment.PARTICIPANT_STATUS_CHOICES, default='accepted')
    is_required = models.BooleanField(default=False)
    is_optional = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'appointments_appointment_participant'
        verbose_name = 'Appointment Participant'
        verbose_name_plural = 'Appointment Participants'
    
    def __str__(self):
        return f"{self.appointment} - {self.participant_type}: {self.participant_name}"


class AppointmentSlot(models.Model):
    """Available appointment slots for scheduling."""
    
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.CASCADE, related_name='appointment_slots')
    practitioner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointment_slots')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_available = models.BooleanField(default=True)
    is_telemedicine = models.BooleanField(default=False)
    appointment_types = models.JSONField(default=list, help_text="Allowed appointment types for this slot")
    max_patients = models.PositiveIntegerField(default=1)
    current_bookings = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'appointments_appointment_slot'
        verbose_name = 'Appointment Slot'
        verbose_name_plural = 'Appointment Slots'
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['facility', 'start_time']),
            models.Index(fields=['practitioner', 'start_time']),
            models.Index(fields=['is_available']),
            models.Index(fields=['is_telemedicine']),
        ]
    
    def __str__(self):
        return f"{self.practitioner.get_full_name()} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def is_fully_booked(self):
        """Check if slot is fully booked."""
        return self.current_bookings >= self.max_patients
    
    @property
    def remaining_capacity(self):
        """Get remaining capacity."""
        return max(0, self.max_patients - self.current_bookings)


class AppointmentReminder(models.Model):
    """Appointment reminder settings and history."""
    
    REMINDER_TYPES = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('phone', 'Phone Call'),
        ('push', 'Push Notification'),
    ]
    
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='reminders')
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPES)
    reminder_time = models.DateTimeField(help_text="When to send the reminder")
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    message = models.TextField(blank=True)
    recipient = models.CharField(max_length=200, help_text="Email or phone number")
    status = models.CharField(max_length=20, default='pending')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'appointments_appointment_reminder'
        verbose_name = 'Appointment Reminder'
        verbose_name_plural = 'Appointment Reminders'
        ordering = ['reminder_time']
    
    def __str__(self):
        return f"{self.appointment} - {self.reminder_type} - {self.reminder_time}"


class AppointmentWaitlist(models.Model):
    """Waitlist for appointment requests."""
    
    STATUS_CHOICES = [
        ('waiting', 'Waiting'),
        ('offered', 'Offered'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('cancelled', 'Cancelled'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='waitlist_entries')
    practitioner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='waitlist_entries')
    preferred_start_time = models.DateTimeField()
    preferred_end_time = models.DateTimeField()
    appointment_type = models.CharField(max_length=20, choices=Appointment.APPOINTMENT_TYPES)
    is_telemedicine = models.BooleanField(default=False)
    priority = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='waiting')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'appointments_appointment_waitlist'
        verbose_name = 'Appointment Waitlist Entry'
        verbose_name_plural = 'Appointment Waitlist Entries'
        ordering = ['priority', 'created_at']
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.preferred_start_time.strftime('%Y-%m-%d %H:%M')}"


class AppointmentSyncLog(models.Model):
    """Log of appointment synchronization operations."""
    
    SYNC_TYPES = [
        ('IMPORT', 'Import from EMR'),
        ('EXPORT', 'Export to EMR'),
        ('UPDATE', 'Update from EMR'),
        ('DELETE', 'Delete from EMR'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('partial', 'Partial Success'),
    ]
    
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name='sync_logs')
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    fhir_resource_id = models.CharField(max_length=100, blank=True)
    fhir_version = models.CharField(max_length=10, blank=True)
    error_message = models.TextField(blank=True)
    sync_data = models.JSONField(default=dict)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'appointments_appointment_sync_log'
        verbose_name = 'Appointment Sync Log'
        verbose_name_plural = 'Appointment Sync Logs'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.appointment} - {self.sync_type} - {self.status}"














