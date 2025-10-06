from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone


class APIResponse:
    """
    Standardized API response format untuk consistency
    """
    
    @staticmethod
    def success(data=None, message="Success", warnings=None, status_code=200):
        """
        Standard success response
        """
        return Response({
            'success': True,
            'data': data or {},
            'message': message,
            'warnings': warnings or [],
            'timestamp': timezone.now().isoformat()
        }, status=status_code)
    
    @staticmethod
    def error(message, code=None, status_code=400, details=None):
        """
        Standard error response
        """
        error_data = {
            'message': message,
            'code': code,
            'timestamp': timezone.now().isoformat()
        }
        
        if details:
            error_data['details'] = details
        
        return Response({
            'success': False,
            'error': error_data
        }, status=status_code)
    
    @staticmethod
    def validation_error(serializer_errors):
        """
        Standard validation error response
        """
        return APIResponse.error(
            message="Validation failed",
            code="VALIDATION_ERROR",
            details=serializer_errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )
    
    @staticmethod  
    def not_found(message="Resource not found"):
        """
        Standard not found response
        """
        return APIResponse.error(
            message=message,
            code="NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND
        )
    
    @staticmethod
    def forbidden(message="Access denied"):
        """
        Standard forbidden response
        """
        return APIResponse.error(
            message=message,
            code="FORBIDDEN", 
            status_code=status.HTTP_403_FORBIDDEN
        )