"""
FHIR Client for communicating with EMR systems.
"""
import logging
import requests
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from django.conf import settings
from django.utils import timezone
from fhirclient import client
from fhirclient.models import fhirdate, fhirreference
import structlog

from .models import FhirConnection, FhirErrorLog

logger = structlog.get_logger(__name__)


class FhirClientError(Exception):
    """Custom exception for FHIR client errors."""
    pass


class FhirClient:
    """FHIR client for communicating with EMR systems."""
    
    def __init__(self, connection: FhirConnection):
        self.connection = connection
        self.base_url = connection.base_url
        self.client_id = connection.client_id
        self.client_secret = connection.client_secret
        self.access_token = connection.access_token
        self.token_expires_at = connection.token_expires_at
        
        # Initialize FHIR client
        self.smart = client.FHIRClient(
            settings={
                'app_id': 'telemedicine-emr-integration',
                'api_base': self.base_url,
                'client_id': self.client_id,
                'client_secret': self.client_secret,
            }
        )
    
    def _authenticate(self) -> bool:
        """Authenticate with the FHIR server and get access token."""
        try:
            # Check if current token is still valid
            if (self.access_token and self.token_expires_at and 
                timezone.now() < self.token_expires_at):
                return True
            
            # Get new token
            auth_url = f"{self.base_url}/auth/token"
            auth_data = {
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
            }
            
            response = requests.post(auth_url, data=auth_data, timeout=30)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data['access_token']
            expires_in = token_data.get('expires_in', 3600)
            self.token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            
            # Update connection
            self.connection.access_token = self.access_token
            self.connection.token_expires_at = self.token_expires_at
            self.connection.status = 'active'
            self.connection.save()
            
            logger.info("FHIR authentication successful", connection_id=self.connection.id)
            return True
            
        except Exception as e:
            logger.error("FHIR authentication failed", 
                        connection_id=self.connection.id, 
                        error=str(e))
            
            # Log error
            FhirErrorLog.objects.create(
                connection=self.connection,
                error_code='AUTH_ERROR',
                error_message=str(e),
                severity='high',
                request_url=auth_url,
                request_data=auth_data
            )
            
            self.connection.status = 'error'
            self.connection.save()
            return False
    
    def _make_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """Make authenticated request to FHIR server."""
        if not self._authenticate():
            raise FhirClientError("Authentication failed")
        
        headers = kwargs.get('headers', {})
        headers['Authorization'] = f'Bearer {self.access_token}'
        headers['Accept'] = 'application/fhir+json'
        headers['Content-Type'] = 'application/fhir+json'
        kwargs['headers'] = headers
        
        try:
            response = requests.request(method, url, timeout=30, **kwargs)
            
            # Handle rate limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                logger.warning("Rate limited, waiting", retry_after=retry_after)
                time.sleep(retry_after)
                return self._make_request(method, url, **kwargs)
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error("FHIR request failed", 
                        method=method, 
                        url=url, 
                        error=str(e))
            
            # Log error
            FhirErrorLog.objects.create(
                connection=self.connection,
                error_code='REQUEST_ERROR',
                error_message=str(e),
                severity='medium',
                request_url=url,
                request_data=kwargs.get('data', kwargs.get('json'))
            )
            
            raise FhirClientError(f"Request failed: {str(e)}")
    
    def get_resource(self, resource_type: str, resource_id: str) -> Optional[Dict]:
        """Get a specific FHIR resource by ID."""
        url = f"{self.base_url}/{resource_type}/{resource_id}"
        
        try:
            response = self._make_request('GET', url)
            return response.json()
        except FhirClientError:
            return None
    
    def search_resources(self, resource_type: str, params: Dict[str, Any] = None) -> List[Dict]:
        """Search for FHIR resources."""
        url = f"{self.base_url}/{resource_type}"
        
        if params:
            query_params = []
            for key, value in params.items():
                if isinstance(value, list):
                    for v in value:
                        query_params.append(f"{key}={v}")
                else:
                    query_params.append(f"{key}={value}")
            
            if query_params:
                url += "?" + "&".join(query_params)
        
        try:
            response = self._make_request('GET', url)
            data = response.json()
            
            # Handle pagination
            resources = data.get('entry', [])
            if 'link' in data:
                # TODO: Implement pagination handling
                pass
            
            return [entry['resource'] for entry in resources if 'resource' in entry]
            
        except FhirClientError:
            return []
    
    def create_resource(self, resource_type: str, resource_data: Dict) -> Optional[Dict]:
        """Create a new FHIR resource."""
        url = f"{self.base_url}/{resource_type}"
        
        try:
            response = self._make_request('POST', url, json=resource_data)
            return response.json()
        except FhirClientError:
            return None
    
    def update_resource(self, resource_type: str, resource_id: str, resource_data: Dict) -> Optional[Dict]:
        """Update an existing FHIR resource."""
        url = f"{self.base_url}/{resource_type}/{resource_id}"
        
        try:
            response = self._make_request('PUT', url, json=resource_data)
            return response.json()
        except FhirClientError:
            return None
    
    def delete_resource(self, resource_type: str, resource_id: str) -> bool:
        """Delete a FHIR resource."""
        url = f"{self.base_url}/{resource_type}/{resource_id}"
        
        try:
            self._make_request('DELETE', url)
            return True
        except FhirClientError:
            return False
    
    def get_patients(self, params: Dict[str, Any] = None) -> List[Dict]:
        """Get patients from FHIR server."""
        return self.search_resources('Patient', params)
    
    def get_appointments(self, params: Dict[str, Any] = None) -> List[Dict]:
        """Get appointments from FHIR server."""
        return self.search_resources('Appointment', params)
    
    def get_observations(self, params: Dict[str, Any] = None) -> List[Dict]:
        """Get observations from FHIR server."""
        return self.search_resources('Observation', params)
    
    def get_diagnostic_reports(self, params: Dict[str, Any] = None) -> List[Dict]:
        """Get diagnostic reports from FHIR server."""
        return self.search_resources('DiagnosticReport', params)
    
    def get_document_references(self, params: Dict[str, Any] = None) -> List[Dict]:
        """Get document references from FHIR server."""
        return self.search_resources('DocumentReference', params)
    
    def test_connection(self) -> bool:
        """Test the connection to the FHIR server."""
        try:
            # Try to get the capability statement
            response = self._make_request('GET', f"{self.base_url}/metadata")
            return response.status_code == 200
        except FhirClientError:
            return False


class FhirResourceManager:
    """Manages FHIR resources in the local database."""
    
    def __init__(self, connection: FhirConnection):
        self.connection = connection
        self.client = FhirClient(connection)
    
    def sync_patients(self, last_sync: datetime = None) -> Dict[str, int]:
        """Synchronize patients from FHIR server."""
        from .models import FhirResource, SyncOperation
        
        # Create sync operation record
        sync_op = SyncOperation.objects.create(
            connection=self.connection,
            operation_type='PATIENT_SYNC',
            status='running',
            started_at=timezone.now()
        )
        
        try:
            # Build search parameters
            params = {}
            if last_sync:
                params['_lastUpdated'] = f"gt{last_sync.isoformat()}"
            
            # Get patients from FHIR server
            patients = self.client.get_patients(params)
            
            processed = 0
            successful = 0
            failed = 0
            
            for patient_data in patients:
                processed += 1
                try:
                    # Extract patient ID
                    patient_id = patient_data['id']
                    last_updated = patient_data.get('meta', {}).get('lastUpdated')
                    
                    if last_updated:
                        last_updated = datetime.fromisoformat(last_updated.replace('Z', '+00:00'))
                    else:
                        last_updated = timezone.now()
                    
                    # Create or update FHIR resource
                    fhir_resource, created = FhirResource.objects.update_or_create(
                        resource_type='Patient',
                        resource_id=patient_id,
                        defaults={
                            'version_id': patient_data.get('meta', {}).get('versionId', '1'),
                            'last_updated': last_updated,
                            'raw_data': patient_data,
                            'is_active': True
                        }
                    )
                    
                    successful += 1
                    logger.info("Patient synced", 
                              patient_id=patient_id, 
                              created=created)
                    
                except Exception as e:
                    failed += 1
                    logger.error("Failed to sync patient", 
                               patient_id=patient_data.get('id'), 
                               error=str(e))
            
            # Update sync operation
            sync_op.status = 'completed'
            sync_op.completed_at = timezone.now()
            sync_op.records_processed = processed
            sync_op.records_successful = successful
            sync_op.records_failed = failed
            sync_op.save()
            
            # Update connection last sync time
            self.connection.last_sync_at = timezone.now()
            self.connection.save()
            
            logger.info("Patient sync completed", 
                       processed=processed, 
                       successful=successful, 
                       failed=failed)
            
            return {
                'processed': processed,
                'successful': successful,
                'failed': failed
            }
            
        except Exception as e:
            sync_op.status = 'failed'
            sync_op.error_message = str(e)
            sync_op.completed_at = timezone.now()
            sync_op.save()
            
            logger.error("Patient sync failed", error=str(e))
            raise
    
    def sync_appointments(self, last_sync: datetime = None) -> Dict[str, int]:
        """Synchronize appointments from FHIR server."""
        from .models import FhirResource, SyncOperation
        
        # Create sync operation record
        sync_op = SyncOperation.objects.create(
            connection=self.connection,
            operation_type='APPOINTMENT_SYNC',
            status='running',
            started_at=timezone.now()
        )
        
        try:
            # Build search parameters
            params = {}
            if last_sync:
                params['_lastUpdated'] = f"gt{last_sync.isoformat()}"
            
            # Get appointments from FHIR server
            appointments = self.client.get_appointments(params)
            
            processed = 0
            successful = 0
            failed = 0
            
            for appointment_data in appointments:
                processed += 1
                try:
                    # Extract appointment ID
                    appointment_id = appointment_data['id']
                    last_updated = appointment_data.get('meta', {}).get('lastUpdated')
                    
                    if last_updated:
                        last_updated = datetime.fromisoformat(last_updated.replace('Z', '+00:00'))
                    else:
                        last_updated = timezone.now()
                    
                    # Create or update FHIR resource
                    fhir_resource, created = FhirResource.objects.update_or_create(
                        resource_type='Appointment',
                        resource_id=appointment_id,
                        defaults={
                            'version_id': appointment_data.get('meta', {}).get('versionId', '1'),
                            'last_updated': last_updated,
                            'raw_data': appointment_data,
                            'is_active': True
                        }
                    )
                    
                    successful += 1
                    logger.info("Appointment synced", 
                              appointment_id=appointment_id, 
                              created=created)
                    
                except Exception as e:
                    failed += 1
                    logger.error("Failed to sync appointment", 
                               appointment_id=appointment_data.get('id'), 
                               error=str(e))
            
            # Update sync operation
            sync_op.status = 'completed'
            sync_op.completed_at = timezone.now()
            sync_op.records_processed = processed
            sync_op.records_successful = successful
            sync_op.records_failed = failed
            sync_op.save()
            
            logger.info("Appointment sync completed", 
                       processed=processed, 
                       successful=successful, 
                       failed=failed)
            
            return {
                'processed': processed,
                'successful': successful,
                'failed': failed
            }
            
        except Exception as e:
            sync_op.status = 'failed'
            sync_op.error_message = str(e)
            sync_op.completed_at = timezone.now()
            sync_op.save()
            
            logger.error("Appointment sync failed", error=str(e))
            raise













