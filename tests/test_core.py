"""
Unit tests for Manager Square core functionality.
"""

import unittest
import tempfile
import os
from pathlib import Path
import sys

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from managersquare.core.insights import eisenhower_quadrant, burnout_risk
from managersquare.core.validators import Validators, validate_task_data, validate_team_member_data
from managersquare.core.config import ConfigManager, UIConfig, TaskConfig
from managersquare.core.exceptions import ValidationError, ConfigurationError

class TestInsights(unittest.TestCase):
    """Test insights and analytics functions."""
    
    def test_eisenhower_quadrant(self):
        """Test Eisenhower matrix quadrant calculation."""
        # Q1: Urgent and Important
        self.assertEqual(eisenhower_quadrant(1, 1), 1)
        # Q2: Not Urgent but Important
        self.assertEqual(eisenhower_quadrant(0, 1), 2)
        # Q3: Urgent but Not Important
        self.assertEqual(eisenhower_quadrant(1, 0), 3)
        # Q4: Not Urgent and Not Important
        self.assertEqual(eisenhower_quadrant(0, 0), 4)
    
    def test_burnout_risk_calculation(self):
        """Test burnout risk calculation."""
        # Empty tasks
        tasks = []
        self.assertEqual(burnout_risk(tasks), 0.0)
        
        # Tasks with Q1 and overdue items
        tasks = [
            {'quadrant': 1, 'status': 'todo', 'due_date': None},
            {'quadrant': 1, 'status': 'in_progress', 'due_date': '2023-01-01'},
            {'quadrant': 2, 'status': 'todo', 'due_date': None}
        ]
        risk = burnout_risk(tasks)
        self.assertGreater(risk, 0)
        self.assertLessEqual(risk, 100)

class TestValidators(unittest.TestCase):
    """Test input validation functions."""
    
    def test_validate_required(self):
        """Test required field validation."""
        # Valid input
        self.assertEqual(Validators.validate_required("test", "field"), "test")
        
        # Invalid input
        with self.assertRaises(ValidationError):
            Validators.validate_required("", "field")
        
        with self.assertRaises(ValidationError):
            Validators.validate_required(None, "field")
    
    def test_validate_string(self):
        """Test string validation."""
        # Valid string
        self.assertEqual(Validators.validate_string("test", "field"), "test")
        
        # Too short
        with self.assertRaises(ValidationError):
            Validators.validate_string("", "field", min_length=1)
        
        # Too long
        with self.assertRaises(ValidationError):
            Validators.validate_string("a" * 501, "field", max_length=500)
    
    def test_validate_quadrant(self):
        """Test quadrant validation."""
        # Valid quadrants
        for q in [1, 2, 3, 4]:
            self.assertEqual(Validators.validate_quadrant(q), q)
        
        # Invalid quadrants
        with self.assertRaises(ValidationError):
            Validators.validate_quadrant(0)
        
        with self.assertRaises(ValidationError):
            Validators.validate_quadrant(5)
    
    def test_validate_task_data(self):
        """Test complete task data validation."""
        # Valid task data
        task_data = {
            'title': 'Test Task',
            'description': 'Test description',
            'owner_id': 1,
            'urgency': 1,
            'importance': 1,
            'status': 'todo',
            'due_date': '2023-12-31',
            'quadrant': 1,
            'objective_id': None
        }
        
        validated = validate_task_data(task_data)
        self.assertEqual(validated['title'], 'Test Task')
        self.assertEqual(validated['urgency'], 1)
        self.assertEqual(validated['importance'], 1)
    
    def test_validate_team_member_data(self):
        """Test team member data validation."""
        # Valid member data
        member_data = {
            'name': 'John Doe',
            'role': 'Engineer',
            'hourly_rate': 100.0
        }
        
        validated = validate_team_member_data(member_data)
        self.assertEqual(validated['name'], 'John Doe')
        self.assertEqual(validated['hourly_rate'], 100.0)

class TestConfig(unittest.TestCase):
    """Test configuration management."""
    
    def setUp(self):
        """Set up test configuration."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.temp_dir) / "test_config"
        self.config_manager = ConfigManager(self.config_dir)
    
    def tearDown(self):
        """Clean up test configuration."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_config_creation(self):
        """Test configuration object creation."""
        self.assertIsInstance(self.config_manager.ui, UIConfig)
        self.assertIsInstance(self.config_manager.task, TaskConfig)
    
    def test_config_save_load(self):
        """Test configuration save and load."""
        # Modify a setting
        self.config_manager.ui.font_size = 16
        
        # Save configuration
        self.config_manager.save_config()
        
        # Create new config manager and load
        new_config_manager = ConfigManager(self.config_dir)
        self.assertEqual(new_config_manager.ui.font_size, 16)
    
    def test_config_validation(self):
        """Test configuration validation."""
        # Valid configuration
        self.assertTrue(self.config_manager.validate_config())
        
        # Invalid configuration
        self.config_manager.ui.font_size = 5  # Too small
        self.assertFalse(self.config_manager.validate_config())
    
    def test_get_set_setting(self):
        """Test getting and setting configuration values."""
        # Set a setting
        self.config_manager.set_setting('ui', 'font_size', 18)
        
        # Get the setting
        value = self.config_manager.get_setting('ui', 'font_size')
        self.assertEqual(value, 18)
        
        # Get non-existent setting
        value = self.config_manager.get_setting('ui', 'non_existent', 'default')
        self.assertEqual(value, 'default')

if __name__ == '__main__':
    unittest.main()
