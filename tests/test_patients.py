"""
Tests for patient management functionality.
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from datetime import date

from apps.patients.models import Patient, PatientIdentifier
from apps.core.models import User

User = get_user_model()


class PatientModelTest(TestCase):
    """Test Patient model functionality."""
    
    def setUp(self):
        self.patient = Patient.objects.create(
            fhir_id='patient-123',
            mrn='MRN001',
            first_name='John',
            last_name='Doe',
            gender='male',
            birth_date=date(1990, 1, 1),
            email='john.doe@example.com',
            phone_number='+1234567890'
        )
    
    def test_patient_creation(self):
        """Test patient creation."""
        self.assertEqual(self.patient.fhir_id, 'patient-123')
        self.assertEqual(self.patient.mrn, 'MRN001')
        self.assertEqual(self.patient.full_name, 'John Doe')
        self.assertEqual(self.patient.age, 34)  # Current year - 1990
    
    def test_patient_str_representation(self):
        """Test patient string representation."""
        expected = 'John Doe (MRN001)'
        self.assertEqual(str(self.patient), expected)
    
    def test_patient_age_calculation(self):
        """Test age calculation."""
        # Patient born in 1990 should be around 34 years old
        self.assertGreaterEqual(self.patient.age, 33)
        self.assertLessEqual(self.patient.age, 35)


class PatientAPITest(APITestCase):
    """Test Patient API endpoints."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        
        self.patient = Patient.objects.create(
            fhir_id='patient-123',
            mrn='MRN001',
            first_name='John',
            last_name='Doe',
            gender='male',
            birth_date=date(1990, 1, 1),
            email='john.doe@example.com'
        )
    
    def test_get_patient_list(self):
        """Test getting patient list."""
        url = reverse('patient-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_get_patient_detail(self):
        """Test getting patient detail."""
        url = reverse('patient-detail', kwargs={'pk': self.patient.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['mrn'], 'MRN001')
    
    def test_create_patient(self):
        """Test creating a new patient."""
        url = reverse('patient-list')
        data = {
            'fhir_id': 'patient-456',
            'mrn': 'MRN002',
            'first_name': 'Jane',
            'last_name': 'Smith',
            'gender': 'female',
            'birth_date': '1985-05-15',
            'email': 'jane.smith@example.com'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Patient.objects.count(), 2)
    
    def test_update_patient(self):
        """Test updating a patient."""
        url = reverse('patient-detail', kwargs={'pk': self.patient.pk})
        data = {
            'fhir_id': 'patient-123',
            'mrn': 'MRN001',
            'first_name': 'John',
            'last_name': 'Smith',  # Changed last name
            'gender': 'male',
            'birth_date': '1990-01-01',
            'email': 'john.smith@example.com'
        }
        response = self.client.put(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.last_name, 'Smith')
    
    def test_search_patients(self):
        """Test patient search functionality."""
        url = reverse('patient-search')
        response = self.client.get(url, {'name': 'John'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_unauthenticated_access(self):
        """Test that unauthenticated requests are rejected."""
        self.client.force_authenticate(user=None)
        url = reverse('patient-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
