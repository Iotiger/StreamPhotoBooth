"""
Audit middleware for tracking user activities.
"""
import json
import time
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth.models import AnonymousUser
from .models import AuditLog


class AuditLogMiddleware(MiddlewareMixin):
    """Middleware to automatically log user activities."""
    
    def process_request(self, request):
        """Process the request and start timing."""
        request._audit_start_time = time.time()
        return None
    
    def process_response(self, request, response):
        """Process the response and log the activity."""
        if hasattr(request, '_audit_start_time'):
            duration = time.time() - request._audit_start_time
            
            # Only log certain types of requests
            if self._should_log_request(request, response):
                self._log_activity(request, response, duration)
        
        return response
    
    def _should_log_request(self, request, response):
        """Determine if this request should be logged."""
        # Skip static files and certain paths
        skip_paths = [
            '/static/',
            '/media/',
            '/admin/jsi18n/',
            '/favicon.ico',
        ]
        
        if any(request.path.startswith(path) for path in skip_paths):
            return False
        
        # Skip certain HTTP methods
        if request.method in ['OPTIONS', 'HEAD']:
            return False
        
        # Skip certain status codes
        if response.status_code in [301, 302, 304]:
            return False
        
        # Only log API requests
        if not request.path.startswith('/api/'):
            return False
        
        return True
    
    def _log_activity(self, request, response, duration):
        """Log the user activity."""
        try:
            # Get user
            user = request.user if hasattr(request, 'user') and not isinstance(request.user, AnonymousUser) else None
            
            # Determine action based on HTTP method
            action_map = {
                'GET': 'READ',
                'POST': 'CREATE',
                'PUT': 'UPDATE',
                'PATCH': 'UPDATE',
                'DELETE': 'DELETE',
            }
            action = action_map.get(request.method, 'UNKNOWN')
            
            # Determine resource type from URL
            resource_type = self._get_resource_type(request.path)
            
            # Get resource ID from URL or request data
            resource_id = self._get_resource_id(request)
            
            # Prepare details
            details = {
                'method': request.method,
                'path': request.path,
                'query_params': dict(request.GET),
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'content_type': request.META.get('CONTENT_TYPE', ''),
            }
            
            # Add request body for non-GET requests (excluding sensitive data)
            if request.method in ['POST', 'PUT', 'PATCH']:
                try:
                    body = request.body.decode('utf-8')
                    if body and len(body) < 10000:  # Limit size
                        # Remove sensitive fields
                        sensitive_fields = ['password', 'token', 'secret', 'key']
                        try:
                            body_data = json.loads(body)
                            for field in sensitive_fields:
                                if field in body_data:
                                    body_data[field] = '***REDACTED***'
                            details['request_body'] = body_data
                        except json.JSONDecodeError:
                            details['request_body'] = body[:1000]  # Truncate if not JSON
                except Exception:
                    pass  # Skip if can't decode body
            
            # Create audit log entry
            AuditLog.objects.create(
                user=user,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                details=details,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
            
        except Exception as e:
            # Don't let audit logging break the request
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to create audit log: {e}")
    
    def _get_resource_type(self, path):
        """Extract resource type from URL path."""
        path_parts = path.strip('/').split('/')
        if len(path_parts) >= 2:
            return path_parts[1].upper().replace('-', '_')
        return 'UNKNOWN'
    
    def _get_resource_id(self, request):
        """Extract resource ID from URL or request data."""
        path_parts = request.path.strip('/').split('/')
        
        # Look for ID in URL path
        for i, part in enumerate(path_parts):
            if part.isdigit():
                return part
        
        # Look for ID in request data
        if hasattr(request, 'data') and 'id' in request.data:
            return str(request.data['id'])
        
        return None
    
    def _get_client_ip(self, request):
        """Get the client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip














