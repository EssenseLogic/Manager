"""
Custom exceptions for Manager Square application.
Provides structured error handling with meaningful error messages.
"""

class ManagerSquareError(Exception):
    """Base exception for all Manager Square errors."""
    
    def __init__(self, message: str, error_code: str = "GENERIC", details: dict = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

class ValidationError(ManagerSquareError):
    """Raised when input validation fails."""
    
    def __init__(self, message: str, field: str = None, value: str = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            details={"field": field, "value": value}
        )

class DatabaseError(ManagerSquareError):
    """Raised when database operations fail."""
    
    def __init__(self, message: str, operation: str = None, table: str = None):
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            details={"operation": operation, "table": table}
        )

class TaskError(ManagerSquareError):
    """Raised when task-related operations fail."""
    
    def __init__(self, message: str, task_id: str = None):
        super().__init__(
            message=message,
            error_code="TASK_ERROR",
            details={"task_id": task_id}
        )

class TeamMemberError(ManagerSquareError):
    """Raised when team member operations fail."""
    
    def __init__(self, message: str, member_id: str = None):
        super().__init__(
            message=message,
            error_code="TEAM_MEMBER_ERROR",
            details={"member_id": member_id}
        )

class OKRError(ManagerSquareError):
    """Raised when OKR operations fail."""
    
    def __init__(self, message: str, okr_id: str = None):
        super().__init__(
            message=message,
            error_code="OKR_ERROR",
            details={"okr_id": okr_id}
        )

class ConfigurationError(ManagerSquareError):
    """Raised when configuration operations fail."""
    
    def __init__(self, message: str, config_key: str = None):
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            details={"config_key": config_key}
        )

class ImportExportError(ManagerSquareError):
    """Raised when import/export operations fail."""
    
    def __init__(self, message: str, file_path: str = None, operation: str = None):
        super().__init__(
            message=message,
            error_code="IMPORT_EXPORT_ERROR",
            details={"file_path": file_path, "operation": operation}
        )
