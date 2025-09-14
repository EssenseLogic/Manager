"""
Unit tests for Manager Square UI components.
"""

import unittest
import sys
import os
from unittest.mock import Mock

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

# Import UI components
from managersquare.ui.widgets.utils import (
    pill, card, modern_button, section_header, 
    status_indicator, metric_card, COLORS
)

class TestUIUtils(unittest.TestCase):
    """Test UI utility functions."""
    
    def setUp(self):
        """Set up test environment."""
        if not QApplication.instance():
            self.app = QApplication([])
        else:
            self.app = QApplication.instance()
    
    def test_pill_creation(self):
        """Test pill widget creation."""
        pill_widget = pill("Test", "primary", "medium")
        self.assertIsNotNone(pill_widget)
        self.assertEqual(pill_widget.text(), "Test")
    
    def test_card_creation(self):
        """Test card widget creation."""
        from PySide6.QtWidgets import QLabel
        inner_widget = QLabel("Test content")
        card_widget = card("Test Card", inner_widget, "Test subtitle")
        self.assertIsNotNone(card_widget)
    
    def test_modern_button_creation(self):
        """Test modern button creation."""
        button = modern_button("Test Button", "primary", "medium")
        self.assertIsNotNone(button)
        self.assertEqual(button.text(), "Test Button")
    
    def test_section_header_creation(self):
        """Test section header creation."""
        header = section_header("Test Header", level=1)
        self.assertIsNotNone(header)
        self.assertEqual(header.text(), "Test Header")
    
    def test_status_indicator_creation(self):
        """Test status indicator creation."""
        indicator = status_indicator("active", "small")
        self.assertIsNotNone(indicator)
        self.assertEqual(indicator.text(), "Active")
    
    def test_metric_card_creation(self):
        """Test metric card creation."""
        metric = metric_card("Test Metric", "100", "Test subtitle", "↑ 10%")
        self.assertIsNotNone(metric)
    
    def test_color_constants(self):
        """Test color constants are defined."""
        self.assertIn('primary', COLORS)
        self.assertIn('success', COLORS)
        self.assertIn('danger', COLORS)
        self.assertIn('warning', COLORS)
        self.assertIn('info', COLORS)

class TestDashboard(unittest.TestCase):
    """Test dashboard functionality."""
    
    def setUp(self):
        """Set up test environment."""
        if not QApplication.instance():
            self.app = QApplication([])
        else:
            self.app = QApplication.instance()
        
        # Mock repository
        self.mock_repo = Mock()
        self.mock_repo.count_tasks.return_value = 10
        self.mock_repo.burnout_risk.return_value = 25.5
    
    def test_dashboard_creation(self):
        """Test dashboard widget creation."""
        from managersquare.ui.widgets.dashboard import Dashboard
        
        dashboard = Dashboard(self.mock_repo)
        self.assertIsNotNone(dashboard)
    
    def test_dashboard_refresh(self):
        """Test dashboard data refresh."""
        from managersquare.ui.widgets.dashboard import Dashboard
        
        dashboard = Dashboard(self.mock_repo)
        dashboard.refresh_data()
        
        # Verify repository methods were called
        self.mock_repo.count_tasks.assert_called()
        self.mock_repo.burnout_risk.assert_called()

class TestTaskBoard(unittest.TestCase):
    """Test task board functionality."""
    
    def setUp(self):
        """Set up test environment."""
        if not QApplication.instance():
            self.app = QApplication([])
        else:
            self.app = QApplication.instance()
        
        # Mock repository
        self.mock_repo = Mock()
        self.mock_repo.list_member_pairs.return_value = [(1, "John Doe"), (2, "Jane Smith")]
        self.mock_repo.all_tasks.return_value = []
        self.mock_repo.member_name.return_value = "John Doe"
    
    def test_task_board_creation(self):
        """Test task board widget creation."""
        from managersquare.ui.widgets.task_board import TaskBoard
        
        task_board = TaskBoard(self.mock_repo)
        self.assertIsNotNone(task_board)
    
    def test_task_board_refresh(self):
        """Test task board data refresh."""
        from managersquare.ui.widgets.task_board import TaskBoard
        
        task_board = TaskBoard(self.mock_repo)
        task_board.refresh()
        
        # Verify repository methods were called
        self.mock_repo.all_tasks.assert_called()

if __name__ == '__main__':
    unittest.main()
