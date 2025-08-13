"""
Tests for FHIR integration functionality.
"""
from django.test import TestCase
from unittest.mock import Mock, patch
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse

from apps.fhir_integration.models import FhirConnection, SyncOperation
from apps.fhir_integration.fhir_client import FhirClient, FhirClientError
from apps.core.models import User, HealthcareFacility


class FhirClientTest(TestCase):
    """Test FHIR client functionality."""
    
    def setUp(self):
        self.facility = HealthcareFacility.objects.create(
            name='Test Hospital',
            facility_type='Hospital',
            fhir_endpoint='https://test-fhir.example.com/fhir/R4',
            fhir_client_id='test-client',
            fhir_client_secret='test-secret'
        )
        
        self.connection = FhirConnection.objects.create(
            facility=self.facility,
            base_url='https://test-fhir.example.com/fhir/R4',
            client_id='test-client',
            client_secret='test-secret',
            status='active'
        )
        
        self.fhir_client = FhirClient(self.connection)
    
    @patch('apps.fhir_integration.fhir_client.requests.post')
    def test_authentication_success(self, mock_post):
        """Test successful FHIR authentication."""
        # Mock successful token response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'access_token': 'test-token',
            'expires_in': 3600
        }
        mock_post.return_value = mock_response
        
        result = self.fhir_client._authenticate()
        self.assertTrue(result)
        self.assertEqual(self.fhir_client.access_token, 'test-token')
    
    @patch('apps.fhir_integration.fhir_client.requests.post')
    def test_authentication_failure(self, mock_post):
        """Test FHIR authentication failure."""
        # Mock failed token response
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.raise_for_status.side_effect = Exception('Unauthorized')
        mock_post.return_value = mock_response
        
        result = self.fhir_client._authenticate()
        self.assertFalse(result)
    
    @patch('apps.fhir_integration.fhir_client.FhirClient._make_request')
    def test_get_patients(self, mock_request):
        """Test getting patients from FHIR server."""
        # Mock FHIR Bundle response
        mock_response = Mock()
        mock_response.json.return_value = {
            'resourceType': 'Bundle',
            'entry': [
                {
                    'resource': {
                        'resourceType': 'Patient',
                        'id': 'patient-123',
                        'name': [{'given': ['John'], 'family': 'Doe'}]
                    }
                }
            ]
        }
        mock_request.return_value = mock_response
        
        patients = self.fhir_client.get_patients()
        self.assertEqual(len(patients), 1)
        self.assertEqual(patients[0]['id'], 'patient-123')
    
    @patch('apps.fhir_integration.fhir_client.FhirClient._make_request')
    def test_get_resource_not_found(self, mock_request):
        """Test handling of resource not found."""
        mock_request.side_effect = FhirClientError('Resource not found')
        
        result = self.fhir_client.get_resource('Patient', '123')
        self.assertIsNone(result)


class FhirIntegrationAPITest(APITestCase):
    """Test FHIR integration API endpoints."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        
        self.facility = HealthcareFacility.objects.create(
            name='Test Hospital',
            facility_type='Hospital',
            fhir_endpoint='https://test-fhir.example.com/fhir/R4',
            fhir_client_id='test-client',
            fhir_client_secret='test-secret'
        )
        
        self.connection = FhirConnection.objects.create(
            facility=self.facility,
            base_url='https://test-fhir.example.com/fhir/R4',
            client_id='test-client',
            client_secret='test-secret',
            status='active'
        )
    
    def test_get_fhir_connections(self):
        """Test getting FHIR connections."""
        url = reverse('fhir-connection-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_create_fhir_connection(self):
        """Test creating a new FHIR connection."""
        facility2 = HealthcareFacility.objects.create(
            name='Test Clinic',
            facility_type='Clinic',
            fhir_endpoint='https://test-clinic.example.com/fhir/R4',
            fhir_client_id='clinic-client',
            fhir_client_secret='clinic-secret'
        )
        
        url = reverse('fhir-connection-list')
        data = {
            'facility': facility2.id,
            'base_url': 'https://test-clinic.example.com/fhir/R4',
            'client_id': 'clinic-client',
            'client_secret': 'clinic-secret',
            'status': 'testing'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(FhirConnection.objects.count(), 2)
    
    @patch('apps.fhir_integration.tasks.test_fhir_connection.delay')
    def test_test_fhir_connection(self, mock_task):
        """Test triggering FHIR connection test."""
        mock_task.return_value.id = 'task-123'
        
        url = reverse('fhir-connection-test', kwargs={'pk': self.connection.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('task_id', response.data)
        mock_task.assert_called_once_with(self.connection.id)
    
    def test_get_sync_operations(self):
        """Test getting sync operations."""
        SyncOperation.objects.create(
            connection=self.connection,
            operation_type='PATIENT_SYNC',
            status='completed',
            records_processed=10,
            records_successful=10,
            records_failed=0
        )
        
        url = reverse('sync-operation-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    @patch('apps.fhir_integration.tasks.sync_patients_from_emr.delay')
    def test_trigger_patient_sync(self, mock_task):
        """Test triggering patient synchronization."""
        mock_task.return_value.id = 'task-456'
        
        url = reverse('trigger-patient-sync')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('task_id', response.data)
        mock_task.assert_called_once()














