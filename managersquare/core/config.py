"""
Configuration management for Manager Square application.
Provides centralized configuration with validation and persistence.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
from dataclasses import dataclass, asdict
from .logger import get_logger
from .exceptions import ConfigurationError

logger = get_logger(__name__)

@dataclass
class UIConfig:
    """UI configuration settings."""
    theme: str = "light"
    font_size: int = 14
    auto_refresh_interval: int = 30
    show_tooltips: bool = True
    compact_mode: bool = False

@dataclass
class TaskConfig:
    """Task management configuration."""
    default_quadrant: int = 2
    auto_classify_on_create: bool = True
    default_due_days: int = 7
    max_task_title_length: int = 200
    max_task_description_length: int = 1000

@dataclass
class OKRConfig:
    """OKR configuration settings."""
    default_target: float = 100.0
    progress_update_reminder_days: int = 7
    quarter_length_days: int = 90
    auto_calculate_progress: bool = True

@dataclass
class TeamConfig:
    """Team management configuration."""
    max_team_size: int = 50
    default_hourly_rate: float = 100.0
    skill_levels: int = 5
    gva_dimensions: list = None

    def __post_init__(self):
        if self.gva_dimensions is None:
            self.gva_dimensions = [
                "Delivery", "Communication", "Systems", 
                "Coaching", "Innovation"
            ]

@dataclass
class NotificationConfig:
    """Notification settings."""
    enable_notifications: bool = True
    notification_sound: bool = True
    email_reminders: bool = False
    reminder_advance_days: int = 1

@dataclass
class BackupConfig:
    """Backup and data management settings."""
    auto_backup_enabled: bool = True
    backup_frequency_days: int = 7
    max_backup_files: int = 10
    export_format: str = "json"

@dataclass
class PerformanceConfig:
    """Performance and optimization settings."""
    cache_size: int = 1000
    query_timeout_seconds: int = 30
    lazy_loading: bool = True
    batch_size: int = 100

class ConfigManager:
    """Centralized configuration management."""
    
    def __init__(self, config_dir: Optional[Path] = None):
        self.config_dir = config_dir or Path.home() / ".managersquare"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        
        # Initialize configuration objects
        self.ui = UIConfig()
        self.task = TaskConfig()
        self.okr = OKRConfig()
        self.team = TeamConfig()
        self.notification = NotificationConfig()
        self.backup = BackupConfig()
        self.performance = PerformanceConfig()
        
        # Load existing configuration
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from file."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Update configuration objects
                self._update_config_object(self.ui, data.get('ui', {}))
                self._update_config_object(self.task, data.get('task', {}))
                self._update_config_object(self.okr, data.get('okr', {}))
                self._update_config_object(self.team, data.get('team', {}))
                self._update_config_object(self.notification, data.get('notification', {}))
                self._update_config_object(self.backup, data.get('backup', {}))
                self._update_config_object(self.performance, data.get('performance', {}))
                
                logger.info("Configuration loaded successfully")
            else:
                logger.info("No existing configuration found, using defaults")
                self.save_config()
                
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise ConfigurationError(f"Failed to load configuration: {e}")
    
    def save_config(self) -> None:
        """Save configuration to file."""
        try:
            config_data = {
                'ui': asdict(self.ui),
                'task': asdict(self.task),
                'okr': asdict(self.okr),
                'team': asdict(self.team),
                'notification': asdict(self.notification),
                'backup': asdict(self.backup),
                'performance': asdict(self.performance)
            }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            logger.info("Configuration saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            raise ConfigurationError(f"Failed to save configuration: {e}")
    
    def _update_config_object(self, config_obj: Any, data: Dict[str, Any]) -> None:
        """Update a configuration object with new data."""
        for key, value in data.items():
            if hasattr(config_obj, key):
                setattr(config_obj, key, value)
    
    def get_setting(self, section: str, key: str, default: Any = None) -> Any:
        """Get a specific configuration setting."""
        try:
            config_obj = getattr(self, section)
            return getattr(config_obj, key, default)
        except AttributeError:
            logger.warning(f"Configuration section '{section}' not found")
            return default
    
    def set_setting(self, section: str, key: str, value: Any) -> None:
        """Set a specific configuration setting."""
        try:
            config_obj = getattr(self, section)
            if hasattr(config_obj, key):
                setattr(config_obj, key, value)
                logger.info(f"Configuration updated: {section}.{key} = {value}")
            else:
                logger.warning(f"Configuration key '{key}' not found in section '{section}'")
        except AttributeError:
            logger.warning(f"Configuration section '{section}' not found")
    
    def reset_to_defaults(self) -> None:
        """Reset all configuration to default values."""
        self.ui = UIConfig()
        self.task = TaskConfig()
        self.okr = OKRConfig()
        self.team = TeamConfig()
        self.notification = NotificationConfig()
        self.backup = BackupConfig()
        self.performance = PerformanceConfig()
        
        logger.info("Configuration reset to defaults")
        self.save_config()
    
    def validate_config(self) -> bool:
        """Validate current configuration settings."""
        try:
            # Validate UI config
            if self.ui.font_size < 8 or self.ui.font_size > 24:
                raise ConfigurationError("Font size must be between 8 and 24")
            
            if self.ui.auto_refresh_interval < 5 or self.ui.auto_refresh_interval > 300:
                raise ConfigurationError("Auto refresh interval must be between 5 and 300 seconds")
            
            # Validate task config
            if self.task.default_quadrant not in [1, 2, 3, 4]:
                raise ConfigurationError("Default quadrant must be 1, 2, 3, or 4")
            
            if self.task.max_task_title_length < 10 or self.task.max_task_title_length > 500:
                raise ConfigurationError("Max task title length must be between 10 and 500")
            
            # Validate OKR config
            if self.okr.default_target <= 0 or self.okr.default_target > 1000:
                raise ConfigurationError("Default OKR target must be between 0 and 1000")
            
            # Validate team config
            if self.team.max_team_size < 1 or self.team.max_team_size > 1000:
                raise ConfigurationError("Max team size must be between 1 and 1000")
            
            if self.team.skill_levels < 1 or self.team.skill_levels > 10:
                raise ConfigurationError("Skill levels must be between 1 and 10")
            
            # Validate backup config
            if self.backup.backup_frequency_days < 1 or self.backup.backup_frequency_days > 365:
                raise ConfigurationError("Backup frequency must be between 1 and 365 days")
            
            if self.backup.max_backup_files < 1 or self.backup.max_backup_files > 100:
                raise ConfigurationError("Max backup files must be between 1 and 100")
            
            logger.info("Configuration validation passed")
            return True
            
        except ConfigurationError as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def export_config(self, file_path: Union[str, Path]) -> None:
        """Export configuration to a file."""
        try:
            config_data = {
                'ui': asdict(self.ui),
                'task': asdict(self.task),
                'okr': asdict(self.okr),
                'team': asdict(self.team),
                'notification': asdict(self.notification),
                'backup': asdict(self.backup),
                'performance': asdict(self.performance)
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Configuration exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting configuration: {e}")
            raise ConfigurationError(f"Failed to export configuration: {e}")
    
    def import_config(self, file_path: Union[str, Path]) -> None:
        """Import configuration from a file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Update configuration objects
            self._update_config_object(self.ui, data.get('ui', {}))
            self._update_config_object(self.task, data.get('task', {}))
            self._update_config_object(self.okr, data.get('okr', {}))
            self._update_config_object(self.team, data.get('team', {}))
            self._update_config_object(self.notification, data.get('notification', {}))
            self._update_config_object(self.backup, data.get('backup', {}))
            self._update_config_object(self.performance, data.get('performance', {}))
            
            # Validate and save
            if self.validate_config():
                self.save_config()
                logger.info(f"Configuration imported from {file_path}")
            else:
                raise ConfigurationError("Imported configuration failed validation")
                
        except Exception as e:
            logger.error(f"Error importing configuration: {e}")
            raise ConfigurationError(f"Failed to import configuration: {e}")

# Global configuration instance
_config_instance: Optional[ConfigManager] = None

def get_config() -> ConfigManager:
    """Get or create the global configuration instance."""
    global _config_instance
    
    if _config_instance is None:
        _config_instance = ConfigManager()
    
    return _config_instance

def reload_config() -> ConfigManager:
    """Reload configuration from file."""
    global _config_instance
    
    if _config_instance is None:
        _config_instance = ConfigManager()
    else:
        _config_instance.load_config()
    
    return _config_instance
