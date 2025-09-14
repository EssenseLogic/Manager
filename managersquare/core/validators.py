"""
Input validation utilities for Manager Square application.
Provides comprehensive validation for all user inputs and data.
"""

import re
from datetime import datetime, date
from typing import Any, Optional, List, Dict
from .exceptions import ValidationError

class Validators:
    """Collection of validation methods for Manager Square data."""
    
    @staticmethod
    def validate_required(value: Any, field_name: str) -> Any:
        """Validate that a required field is not empty."""
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationError(f"{field_name} is required", field=field_name)
        return value
    
    @staticmethod
    def validate_string(value: Any, field_name: str, min_length: int = 1, max_length: int = 500) -> str:
        """Validate string input with length constraints."""
        if not isinstance(value, str):
            raise ValidationError(f"{field_name} must be a string", field=field_name)
        
        value = value.strip()
        if len(value) < min_length:
            raise ValidationError(f"{field_name} must be at least {min_length} characters", field=field_name)
        if len(value) > max_length:
            raise ValidationError(f"{field_name} must be no more than {max_length} characters", field=field_name)
        
        return value
    
    @staticmethod
    def validate_email(value: str, field_name: str = "email") -> str:
        """Validate email format."""
        if not value:
            raise ValidationError(f"{field_name} is required", field=field_name)
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, value):
            raise ValidationError(f"{field_name} must be a valid email address", field=field_name)
        
        return value
    
    @staticmethod
    def validate_positive_integer(value: Any, field_name: str, min_value: int = 0) -> int:
        """Validate positive integer input."""
        try:
            int_value = int(value)
        except (ValueError, TypeError):
            raise ValidationError(f"{field_name} must be a valid integer", field=field_name)
        
        if int_value < min_value:
            raise ValidationError(f"{field_name} must be at least {min_value}", field=field_name)
        
        return int_value
    
    @staticmethod
    def validate_positive_float(value: Any, field_name: str, min_value: float = 0.0) -> float:
        """Validate positive float input."""
        try:
            float_value = float(value)
        except (ValueError, TypeError):
            raise ValidationError(f"{field_name} must be a valid number", field=field_name)
        
        if float_value < min_value:
            raise ValidationError(f"{field_name} must be at least {min_value}", field=field_name)
        
        return float_value
    
    @staticmethod
    def validate_quadrant(value: Any, field_name: str = "quadrant") -> int:
        """Validate Eisenhower quadrant value."""
        int_value = Validators.validate_positive_integer(value, field_name, min_value=1)
        if int_value not in [1, 2, 3, 4]:
            raise ValidationError(f"{field_name} must be 1, 2, 3, or 4", field=field_name)
        return int_value
    
    @staticmethod
    def validate_urgency(value: Any, field_name: str = "urgency") -> int:
        """Validate urgency level (0 or 1)."""
        int_value = Validators.validate_positive_integer(value, field_name, min_value=0)
        if int_value not in [0, 1]:
            raise ValidationError(f"{field_name} must be 0 (not urgent) or 1 (urgent)", field=field_name)
        return int_value
    
    @staticmethod
    def validate_importance(value: Any, field_name: str = "importance") -> int:
        """Validate importance level (0 or 1)."""
        int_value = Validators.validate_positive_integer(value, field_name, min_value=0)
        if int_value not in [0, 1]:
            raise ValidationError(f"{field_name} must be 0 (not important) or 1 (important)", field=field_name)
        return int_value
    
    @staticmethod
    def validate_date_string(value: str, field_name: str = "date") -> str:
        """Validate ISO date string format."""
        if not value:
            return ""
        
        try:
            datetime.fromisoformat(value)
            return value
        except ValueError:
            raise ValidationError(f"{field_name} must be in ISO format (YYYY-MM-DD)", field=field_name)
    
    @staticmethod
    def validate_task_status(value: str, field_name: str = "status") -> str:
        """Validate task status."""
        valid_statuses = ["todo", "in_progress", "done", "cancelled"]
        if value not in valid_statuses:
            raise ValidationError(f"{field_name} must be one of: {', '.join(valid_statuses)}", field=field_name)
        return value
    
    @staticmethod
    def validate_okr_progress(value: Any, field_name: str = "progress") -> float:
        """Validate OKR progress (0.0 to 1.0)."""
        float_value = Validators.validate_positive_float(value, field_name, min_value=0.0)
        if float_value > 1.0:
            raise ValidationError(f"{field_name} must be between 0.0 and 1.0", field=field_name)
        return float_value
    
    @staticmethod
    def validate_member_id(value: Any, field_name: str = "member_id", required: bool = False) -> Optional[int]:
        """Validate team member ID."""
        if value is None or value == "":
            if required:
                raise ValidationError(f"{field_name} is required", field=field_name)
            return None
        
        return Validators.validate_positive_integer(value, field_name, min_value=1)
    
    @staticmethod
    def validate_gva_score(value: Any, field_name: str = "gva_score") -> float:
        """Validate GVA score (0.0 to 1.0)."""
        float_value = Validators.validate_positive_float(value, field_name, min_value=0.0)
        if float_value > 1.0:
            raise ValidationError(f"{field_name} must be between 0.0 and 1.0", field=field_name)
        return float_value
    
    @staticmethod
    def validate_severity(value: str, field_name: str = "severity") -> str:
        """Validate incident severity."""
        valid_severities = ["SEV1", "SEV2", "SEV3"]
        if value not in valid_severities:
            raise ValidationError(f"{field_name} must be one of: {', '.join(valid_severities)}", field=field_name)
        return value
    
    @staticmethod
    def validate_big_bet_stage(value: str, field_name: str = "stage") -> str:
        """Validate big bet stage."""
        valid_stages = ["Idea", "G1", "G2", "Build", "Scale", "Sunset"]
        if value not in valid_stages:
            raise ValidationError(f"{field_name} must be one of: {', '.join(valid_stages)}", field=field_name)
        return value
    
    @staticmethod
    def validate_risk_level(value: str, field_name: str = "risk") -> str:
        """Validate risk level."""
        valid_risks = ["Low", "Medium", "High"]
        if value not in valid_risks:
            raise ValidationError(f"{field_name} must be one of: {', '.join(valid_risks)}", field=field_name)
        return value

def validate_task_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate complete task data."""
    validated = {}
    
    # Required fields
    validated['title'] = Validators.validate_string(data.get('title', ''), 'title', min_length=1, max_length=200)
    validated['description'] = Validators.validate_string(data.get('description', ''), 'description', min_length=0, max_length=1000)
    
    # Optional fields with defaults
    validated['owner_id'] = Validators.validate_member_id(data.get('owner_id'), 'owner_id', required=False)
    validated['urgency'] = Validators.validate_urgency(data.get('urgency', 0), 'urgency')
    validated['importance'] = Validators.validate_importance(data.get('importance', 1), 'importance')
    validated['status'] = Validators.validate_task_status(data.get('status', 'todo'), 'status')
    validated['due_date'] = Validators.validate_date_string(data.get('due_date', ''), 'due_date')
    validated['quadrant'] = Validators.validate_quadrant(data.get('quadrant', 2), 'quadrant')
    validated['objective_id'] = Validators.validate_member_id(data.get('objective_id'), 'objective_id', required=False)
    
    return validated

def validate_team_member_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate complete team member data."""
    validated = {}
    
    # Required fields
    validated['name'] = Validators.validate_string(data.get('name', ''), 'name', min_length=1, max_length=100)
    validated['role'] = Validators.validate_string(data.get('role', ''), 'role', min_length=0, max_length=100)
    validated['hourly_rate'] = Validators.validate_positive_float(data.get('hourly_rate', 0.0), 'hourly_rate')
    
    return validated

def validate_okr_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate complete OKR data."""
    validated = {}
    
    # Required fields
    validated['title'] = Validators.validate_string(data.get('title', ''), 'title', min_length=1, max_length=200)
    validated['owner_id'] = Validators.validate_member_id(data.get('owner_id'), 'owner_id', required=True)
    validated['start_date'] = Validators.validate_date_string(data.get('start_date', ''), 'start_date')
    validated['end_date'] = Validators.validate_date_string(data.get('end_date', ''), 'end_date')
    
    return validated

def validate_key_result_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate complete key result data."""
    validated = {}
    
    # Required fields
    validated['objective_id'] = Validators.validate_positive_integer(data.get('objective_id'), 'objective_id', min_value=1)
    validated['description'] = Validators.validate_string(data.get('description', ''), 'description', min_length=1, max_length=500)
    validated['target'] = Validators.validate_positive_float(data.get('target', 100.0), 'target')
    validated['current'] = Validators.validate_positive_float(data.get('current', 0.0), 'current')
    
    return validated
