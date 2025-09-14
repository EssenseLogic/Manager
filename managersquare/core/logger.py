"""
Logging configuration for Manager Square application.
Provides structured logging for debugging, monitoring, and audit trails.
"""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

class ManagerSquareLogger:
    """Centralized logging configuration for Manager Square."""
    
    def __init__(self, name: str = "managersquare", level: str = "INFO"):
        self.name = name
        self.level = getattr(logging, level.upper(), logging.INFO)
        self._setup_logging()
    
    def _setup_logging(self):
        """Configure logging with file and console handlers."""
        # Create logs directory
        log_dir = Path.home() / ".managersquare" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure logger
        logger = logging.getLogger(self.name)
        logger.setLevel(self.level)
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # File handler with rotation
        log_file = log_dir / f"{self.name}_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.level)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        self.logger = logger
    
    def get_logger(self) -> logging.Logger:
        """Get the configured logger instance."""
        return self.logger

# Global logger instance
_logger_instance: Optional[ManagerSquareLogger] = None

def get_logger(name: str = "managersquare") -> logging.Logger:
    """Get or create a logger instance."""
    global _logger_instance
    
    if _logger_instance is None:
        # Check for environment variable for log level
        log_level = os.getenv("MANAGERSQUARE_LOG_LEVEL", "INFO")
        _logger_instance = ManagerSquareLogger(name, log_level)
    
    return _logger_instance.get_logger()

def log_function_call(func):
    """Decorator to log function calls for debugging."""
    def wrapper(*args, **kwargs):
        logger = get_logger()
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} failed with error: {str(e)}")
            raise
    return wrapper

def log_database_operation(operation: str, table: str, **kwargs):
    """Log database operations for audit trail."""
    logger = get_logger()
    logger.info(f"DB {operation.upper()}: {table} - {kwargs}")

def log_user_action(action: str, user: str = "system", **kwargs):
    """Log user actions for audit trail."""
    logger = get_logger()
    logger.info(f"USER ACTION: {action} by {user} - {kwargs}")

def log_error(error: Exception, context: str = "", **kwargs):
    """Log errors with context."""
    logger = get_logger()
    logger.error(f"ERROR in {context}: {str(error)} - {kwargs}", exc_info=True)

def log_performance(operation: str, duration: float, **kwargs):
    """Log performance metrics."""
    logger = get_logger()
    logger.info(f"PERFORMANCE: {operation} took {duration:.3f}s - {kwargs}")

# Initialize logging on module import
get_logger()
