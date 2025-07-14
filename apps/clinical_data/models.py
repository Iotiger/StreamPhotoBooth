"""
Clinical Data models for the telemedicine EMR integration system.
"""
from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.core.models import User, HealthcareFacility
from apps.patients.models import Patient


class VitalSign(models.Model):
    """Vital signs measurements."""
    
    VITAL_TYPES = [
        ('body_temperature', 'Body Temperature'),
        ('heart_rate', 'Heart Rate'),
        ('blood_pressure_systolic', 'Blood Pressure (Systolic)'),
        ('blood_pressure_diastolic', 'Blood Pressure (Diastolic)'),
        ('respiratory_rate', 'Respiratory Rate'),
        ('oxygen_saturation', 'Oxygen Saturation'),
        ('height', 'Height'),
        ('weight', 'Weight'),
        ('bmi', 'Body Mass Index'),
        ('pain_scale', 'Pain Scale'),
        ('glucose', 'Blood Glucose'),
        ('other', 'Other'),
    ]
    
    UNITS = [
        ('C', 'Celsius'),
        ('F', 'Fahrenheit'),
        ('bpm', 'Beats per minute'),
        ('mmHg', 'Millimeters of mercury'),
        ('breaths/min', 'Breaths per minute'),
        ('%', 'Percent'),
        ('cm', 'Centimeters'),
        ('in', 'Inches'),
        ('kg', 'Kilograms'),
        ('lbs', 'Pounds'),
        ('mg/dL', 'Milligrams per deciliter'),
        ('mmol/L', 'Millimoles per liter'),
        ('scale', 'Scale'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='vital_signs')
    vital_type = models.CharField(max_length=30, choices=VITAL_TYPES)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, choices=UNITS)
    measurement_time = models.DateTimeField()
    measured_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.SET_NULL, null=True, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    notes = models.TextField(blank=True)
    is_abnormal = models.BooleanField(default=False)
    reference_range = models.CharField(max_length=100, blank=True)
    device_used = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinical_data_vital_sign'
        verbose_name = 'Vital Sign'
        verbose_name_plural = 'Vital Signs'
        ordering = ['-measurement_time']
        indexes = [
            models.Index(fields=['patient', 'vital_type', 'measurement_time']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['measurement_time']),
            models.Index(fields=['is_abnormal']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.get_vital_type_display()}: {self.value} {self.unit}"


class LabResult(models.Model):
    """Laboratory test results."""
    
    STATUS_CHOICES = [
        ('registered', 'Registered'),
        ('preliminary', 'Preliminary'),
        ('final', 'Final'),
        ('amended', 'Amended'),
        ('corrected', 'Corrected'),
        ('cancelled', 'Cancelled'),
        ('entered-in-error', 'Entered in Error'),
        ('unknown', 'Unknown'),
    ]
    
    CATEGORIES = [
        ('chemistry', 'Chemistry'),
        ('hematology', 'Hematology'),
        ('microbiology', 'Microbiology'),
        ('immunology', 'Immunology'),
        ('pathology', 'Pathology'),
        ('urinalysis', 'Urinalysis'),
        ('blood_bank', 'Blood Bank'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='lab_results')
    test_name = models.CharField(max_length=200)
    test_code = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='final')
    
    # Results
    result_value = models.CharField(max_length=200, blank=True)
    result_unit = models.CharField(max_length=50, blank=True)
    reference_range = models.CharField(max_length=200, blank=True)
    is_abnormal = models.BooleanField(default=False)
    interpretation = models.CharField(max_length=100, blank=True)  # high, low, normal, etc.
    
    # Timing
    collection_time = models.DateTimeField(null=True, blank=True)
    result_time = models.DateTimeField()
    reported_time = models.DateTimeField(null=True, blank=True)
    
    # Personnel
    ordering_physician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ordered_labs')
    performing_lab = models.CharField(max_length=200, blank=True)
    reporting_physician = models.CharField(max_length=200, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    notes = models.TextField(blank=True)
    specimen_type = models.CharField(max_length=100, blank=True)
    specimen_id = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinical_data_lab_result'
        verbose_name = 'Lab Result'
        verbose_name_plural = 'Lab Results'
        ordering = ['-result_time']
        indexes = [
            models.Index(fields=['patient', 'test_name', 'result_time']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['result_time']),
            models.Index(fields=['is_abnormal']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.test_name}: {self.result_value}"


class Diagnosis(models.Model):
    """Patient diagnoses."""
    
    DIAGNOSIS_TYPES = [
        ('primary', 'Primary'),
        ('secondary', 'Secondary'),
        ('differential', 'Differential'),
        ('rule_out', 'Rule Out'),
        ('history', 'History of'),
        ('family', 'Family History'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('resolved', 'Resolved'),
        ('inactive', 'Inactive'),
        ('chronic', 'Chronic'),
        ('acute', 'Acute'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='diagnoses')
    diagnosis_code = models.CharField(max_length=20, help_text="ICD-10 or ICD-9 code")
    diagnosis_name = models.CharField(max_length=500)
    diagnosis_type = models.CharField(max_length=20, choices=DIAGNOSIS_TYPES, default='primary')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Timing
    onset_date = models.DateField(null=True, blank=True)
    resolution_date = models.DateField(null=True, blank=True)
    diagnosis_date = models.DateField()
    
    # Personnel
    diagnosing_physician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.SET_NULL, null=True, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    notes = models.TextField(blank=True)
    severity = models.CharField(max_length=50, blank=True)
    laterality = models.CharField(max_length=50, blank=True)  # left, right, bilateral
    is_primary_cause = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinical_data_diagnosis'
        verbose_name = 'Diagnosis'
        verbose_name_plural = 'Diagnoses'
        ordering = ['-diagnosis_date']
        indexes = [
            models.Index(fields=['patient', 'diagnosis_code']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['diagnosis_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.diagnosis_name} ({self.diagnosis_code})"


class Medication(models.Model):
    """Patient medications."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('discontinued', 'Discontinued'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('entered-in-error', 'Entered in Error'),
        ('stopped', 'Stopped'),
        ('draft', 'Draft'),
        ('unknown', 'Unknown'),
    ]
    
    ROUTES = [
        ('oral', 'Oral'),
        ('topical', 'Topical'),
        ('injection', 'Injection'),
        ('inhalation', 'Inhalation'),
        ('intravenous', 'Intravenous'),
        ('intramuscular', 'Intramuscular'),
        ('subcutaneous', 'Subcutaneous'),
        ('rectal', 'Rectal'),
        ('vaginal', 'Vaginal'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='medications')
    medication_name = models.CharField(max_length=200)
    generic_name = models.CharField(max_length=200, blank=True)
    medication_code = models.CharField(max_length=50, blank=True)  # NDC or RxNorm code
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Dosage
    dosage = models.CharField(max_length=100, blank=True)
    dosage_unit = models.CharField(max_length=50, blank=True)
    frequency = models.CharField(max_length=100, blank=True)  # daily, twice daily, etc.
    route = models.CharField(max_length=20, choices=ROUTES, blank=True)
    quantity = models.CharField(max_length=100, blank=True)
    
    # Timing
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    prescribed_date = models.DateField()
    
    # Personnel
    prescribing_physician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='prescribed_medications')
    pharmacy = models.CharField(max_length=200, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    notes = models.TextField(blank=True)
    indication = models.CharField(max_length=500, blank=True)
    side_effects = models.TextField(blank=True)
    is_prn = models.BooleanField(default=False, help_text="As needed medication")
    refills_remaining = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinical_data_medication'
        verbose_name = 'Medication'
        verbose_name_plural = 'Medications'
        ordering = ['-prescribed_date']
        indexes = [
            models.Index(fields=['patient', 'medication_name']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['prescribed_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.medication_name}"


class Procedure(models.Model):
    """Medical procedures performed on patients."""
    
    STATUS_CHOICES = [
        ('preparation', 'Preparation'),
        ('in-progress', 'In Progress'),
        ('not-done', 'Not Done'),
        ('on-hold', 'On Hold'),
        ('stopped', 'Stopped'),
        ('completed', 'Completed'),
        ('entered-in-error', 'Entered in Error'),
        ('unknown', 'Unknown'),
    ]
    
    CATEGORIES = [
        ('diagnostic', 'Diagnostic'),
        ('therapeutic', 'Therapeutic'),
        ('surgical', 'Surgical'),
        ('preventive', 'Preventive'),
        ('palliative', 'Palliative'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='procedures')
    procedure_name = models.CharField(max_length=200)
    procedure_code = models.CharField(max_length=50, blank=True)  # CPT or ICD-10-PCS code
    category = models.CharField(max_length=20, choices=CATEGORIES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    
    # Timing
    procedure_date = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    
    # Personnel
    performing_physician = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='performed_procedures')
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.SET_NULL, null=True, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    notes = models.TextField(blank=True)
    indication = models.CharField(max_length=500, blank=True)
    outcome = models.CharField(max_length=200, blank=True)
    complications = models.TextField(blank=True)
    anesthesia_type = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clinical_data_procedure'
        verbose_name = 'Procedure'
        verbose_name_plural = 'Procedures'
        ordering = ['-procedure_date']
        indexes = [
            models.Index(fields=['patient', 'procedure_name', 'procedure_date']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['procedure_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.procedure_name}"


class ClinicalNote(models.Model):
    """Clinical notes and documentation."""
    
    NOTE_TYPES = [
        ('progress_note', 'Progress Note'),
        ('consultation', 'Consultation'),
        ('discharge_summary', 'Discharge Summary'),
        ('operative_note', 'Operative Note'),
        ('procedure_note', 'Procedure Note'),
        ('admission_note', 'Admission Note'),
        ('history_physical', 'History and Physical'),
        ('assessment_plan', 'Assessment and Plan'),
        ('telemedicine_consultation', 'Telemedicine Consultation'),
        ('other', 'Other'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='clinical_notes')
    note_type = models.CharField(max_length=30, choices=NOTE_TYPES)
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    # Timing
    note_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Personnel
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    facility = models.ForeignKey(HealthcareFacility, on_delete=models.SET_NULL, null=True, blank=True)
    
    # FHIR Integration
    fhir_id = models.CharField(max_length=100, unique=True, blank=True)
    fhir_version = models.CharField(max_length=10, default='4.0')
    fhir_last_updated = models.DateTimeField(null=True, blank=True)
    fhir_raw_data = models.JSONField(default=dict)
    
    # Additional Information
    is_confidential = models.BooleanField(default=False)
    is_final = models.BooleanField(default=True)
    attachments = models.JSONField(default=list, help_text="List of attached files")
    
    class Meta:
        db_table = 'clinical_data_clinical_note'
        verbose_name = 'Clinical Note'
        verbose_name_plural = 'Clinical Notes'
        ordering = ['-note_date']
        indexes = [
            models.Index(fields=['patient', 'note_type', 'note_date']),
            models.Index(fields=['fhir_id']),
            models.Index(fields=['note_date']),
            models.Index(fields=['author']),
        ]
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.title}"


class ClinicalDataSyncLog(models.Model):
    """Log of clinical data synchronization operations."""
    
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
    
    DATA_TYPES = [
        ('VITAL_SIGN', 'Vital Sign'),
        ('LAB_RESULT', 'Lab Result'),
        ('DIAGNOSIS', 'Diagnosis'),
        ('MEDICATION', 'Medication'),
        ('PROCEDURE', 'Procedure'),
        ('CLINICAL_NOTE', 'Clinical Note'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='clinical_data_sync_logs')
    data_type = models.CharField(max_length=20, choices=DATA_TYPES)
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    fhir_resource_id = models.CharField(max_length=100, blank=True)
    fhir_version = models.CharField(max_length=10, blank=True)
    error_message = models.TextField(blank=True)
    sync_data = models.JSONField(default=dict)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'clinical_data_sync_log'
        verbose_name = 'Clinical Data Sync Log'
        verbose_name_plural = 'Clinical Data Sync Logs'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.patient.full_name} - {self.data_type} - {self.sync_type} - {self.status}"













