"""
Patient models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator
from apps.core.models import User, HealthcareFacility


class Patient(models.Model):
    """Patient model representing a patient in the system."""
    
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('unknown', 'Unknown'),
    ]
    
    MARITAL_STATUS_CHOICES = [
        ('single', 'Single'),
        ('married', 'Married'),
        ('divorced', 'Divorced'),
        ('widowed', 'Widowed'),
        ('separated', 'Separated'),
        ('unknown', 'Unknown'),
    ]
    
    # Basic Information
    fhir_id = models.CharField(max_length=100, unique=True, help_text="FHIR Patient ID")
    mrn = models.CharField(max_length=50, unique=True, help_text="Medical Record Number")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    prefix = models.CharField(max_length=20, blank=True)
    suffix = models.CharField(max_length=20, blank=True)
    
    # Demographics
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    birth_date = models.DateField()
    marital_status = models.CharField(max_length=20, choices=MARITAL_STATUS_CHOICES, blank=True)
    race = models.CharField(max_length=100, blank=True)
    ethnicity = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=10, default='en', help_text="Primary language code")
    
    # Contact Information
    phone_regex = RegexValidator(regex=r'^\+?1?\d{9,15}$', message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.")
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    email = models.EmailField(blank=True)
    
    # Address
    address_line1 = models.CharField(max_length=200, blank=True)
    address_line2 = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=50, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=50, default='US')
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=200, blank=True)
    emergency_contact_phone = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    emergency_contact_relationship = models.CharField(max_length=50, blank=True)
    
    # Medical Information
    primary_care_physician = models.CharField(max_length=200, blank=True)
    insurance_provider = models.CharField(max_length=200, blank=True)
    insurance_policy_number = models.CharField(max_length=100, blank=True)
    allergies = models.TextField(blank=True, help_text="Known allergies")
    medical_conditions = models.TextField(blank=True, help_text="Current medical conditions")
    medications = models.TextField(blank=True, help_text="Current medications")
    
    # System Information
    is_active = models.BooleanField(default=True)
    is_deceased = models.BooleanField(default=False)
    deceased_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    
    # FHIR Integration
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict, help_text="Raw FHIR Patient resource data")
    
    class Meta:
        db_table = 'patients_patient'
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'
        ordering = ['last_name', 'first_name']
        indexes = [
            models.Index(fields=['fhir_id']),
            models.Index(fields=['mrn']),
            models.Index(fields=['last_name', 'first_name']),
            models.Index(fields=['birth_date']),
            models.Index(fields=['is_active']),
            models.Index(fields=['last_sync_at']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.mrn})"
    
    @property
    def full_name(self):
        """Return the patient's full name."""
        parts = [self.prefix, self.first_name, self.middle_name, self.last_name, self.suffix]
        return ' '.join(filter(None, parts))
    
    @property
    def age(self):
        """Calculate patient's age."""
        today = timezone.now().date()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))


class PatientIdentifier(models.Model):
    """Patient identifiers (MRN, SSN, etc.)."""
    
    IDENTIFIER_TYPES = [
        ('MRN', 'Medical Record Number'),
        ('SSN', 'Social Security Number'),
        ('DL', 'Driver License'),
        ('PPN', 'Passport Number'),
        ('MA', 'Medicaid'),
        ('MC', 'Medicare'),
        ('TAX', 'Tax ID'),
        ('NI', 'National Identifier'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='identifiers')
    identifier_type = models.CharField(max_length=10, choices=IDENTIFIER_TYPES)
    value = models.CharField(max_length=100)
    system = models.URLField(max_length=500, blank=True, help_text="Identifier system URI")
    use = models.CharField(max_length=20, blank=True, help_text="Identifier use (usual, official, temp, etc.)")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'patients_patient_identifier'
        verbose_name = 'Patient Identifier'
        verbose_name_plural = 'Patient Identifiers'
        unique_together = ['patient', 'identifier_type', 'value']
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.identifier_type}: {self.value}"


class PatientContact(models.Model):
    """Patient contact information."""
    
    CONTACT_TYPES = [
        ('phone', 'Phone'),
        ('email', 'Email'),
        ('fax', 'Fax'),
        ('pager', 'Pager'),
        ('url', 'URL'),
        ('sms', 'SMS'),
        ('other', 'Other'),
    ]
    
    CONTACT_USE = [
        ('home', 'Home'),
        ('work', 'Work'),
        ('temp', 'Temporary'),
        ('old', 'Old'),
        ('mobile', 'Mobile'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='contacts')
    contact_type = models.CharField(max_length=20, choices=CONTACT_TYPES)
    contact_use = models.CharField(max_length=20, choices=CONTACT_USE, blank=True)
    value = models.CharField(max_length=200)
    is_preferred = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'patients_patient_contact'
        verbose_name = 'Patient Contact'
        verbose_name_plural = 'Patient Contacts'
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.contact_type}: {self.value}"


class PatientRelationship(models.Model):
    """Patient relationships (family members, guardians, etc.)."""
    
    RELATIONSHIP_TYPES = [
        ('spouse', 'Spouse'),
        ('child', 'Child'),
        ('parent', 'Parent'),
        ('sibling', 'Sibling'),
        ('guardian', 'Guardian'),
        ('emergency_contact', 'Emergency Contact'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='relationships')
    related_patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='related_to', null=True, blank=True)
    relationship_type = models.CharField(max_length=30, choices=RELATIONSHIP_TYPES)
    related_person_name = models.CharField(max_length=200, blank=True)
    related_person_phone = models.CharField(max_length=20, blank=True)
    is_emergency_contact = models.BooleanField(default=False)
    is_guardian = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'patients_patient_relationship'
        verbose_name = 'Patient Relationship'
        verbose_name_plural = 'Patient Relationships'
    
    def __str__(self):
        if self.related_patient:
            return f"{self.patient.full_name} - {self.relationship_type} - {self.related_patient.full_name}"
        return f"{self.patient.full_name} - {self.relationship_type} - {self.related_person_name}"


class PatientNote(models.Model):
    """Patient notes and comments."""
    
    NOTE_TYPES = [
        ('general', 'General Note'),
        ('medical', 'Medical Note'),
        ('social', 'Social History'),
        ('family', 'Family History'),
        ('allergy', 'Allergy Note'),
        ('medication', 'Medication Note'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='notes')
    note_type = models.CharField(max_length=20, choices=NOTE_TYPES, default='general')
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_private = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'patients_patient_note'
        verbose_name = 'Patient Note'
        verbose_name_plural = 'Patient Notes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.title}"


class PatientSyncLog(models.Model):
    """Log of patient synchronization operations."""
    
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
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='sync_logs')
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    fhir_resource_id = models.CharField(max_length=100, blank=True)
    fhir_version = models.CharField(max_length=10, blank=True)
    error_message = models.TextField(blank=True)
    sync_data = models.JSONField(default=dict)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'patients_patient_sync_log'
        verbose_name = 'Patient Sync Log'
        verbose_name_plural = 'Patient Sync Logs'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.sync_type} - {self.status}"
