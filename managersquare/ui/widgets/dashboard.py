
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame
from PySide6.QtCore import Qt, QTimer
from ..widgets.utils import (
    pill, metric_card, section_header, modern_button, 
    status_indicator, card, COLORS
)

class Dashboard(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        self.setup_ui()
        self.refresh_data()
        
        # Auto-refresh every 30 seconds
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(30000)
    
    def setup_ui(self):
        """Set up the dashboard UI with modern styling."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Set background color
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {COLORS['background']};
            }}
        """)
        
        # Header
        header = section_header("Manager² Dashboard", level=1)
        layout.addWidget(header)
        
        # Key Metrics Row
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(16)
        
        # Get metrics
        total_tasks = self.repo.count_tasks()
        q1_tasks = self.repo.count_tasks(quadrant=1)
        q2_tasks = self.repo.count_tasks(quadrant=2)
        burnout_risk = self.repo.burnout_risk()
        
        # Create metric cards
        self.tasks_card = metric_card("Total Tasks", str(total_tasks), "All quadrants")
        self.q1_card = metric_card("Q1 Do Now", str(q1_tasks), "Urgent & Important")
        self.q2_card = metric_card("Q2 Schedule", str(q2_tasks), "Important, Not Urgent")
        
        # Burnout risk with color coding
        risk_color = "danger" if burnout_risk > 70 else "warning" if burnout_risk > 40 else "success"
        self.burnout_card = metric_card(
            "Burnout Risk", 
            f"{burnout_risk}%", 
            "Team wellness indicator"
        )
        self.burnout_card.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['surface']};
                border: 2px solid {COLORS[risk_color]};
                border-radius: 12px;
                padding: 16px;
                margin: 4px;
            }}
        """)
        
        metrics_layout.addWidget(self.tasks_card)
        metrics_layout.addWidget(self.q1_card)
        metrics_layout.addWidget(self.q2_card)
        metrics_layout.addWidget(self.burnout_card)
        layout.addLayout(metrics_layout)
        
        # Action Buttons
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(12)
        
        refresh_btn = modern_button("Refresh Data", "secondary", "medium")
        refresh_btn.clicked.connect(self.refresh_data)
        
        auto_classify_btn = modern_button("Auto-Classify Tasks", "primary", "medium")
        auto_classify_btn.clicked.connect(self.auto_classify_tasks)
        
        view_tasks_btn = modern_button("View Task Board", "ghost", "medium")
        view_tasks_btn.clicked.connect(self.open_task_board)
        
        actions_layout.addWidget(refresh_btn)
        actions_layout.addWidget(auto_classify_btn)
        actions_layout.addWidget(view_tasks_btn)
        actions_layout.addStretch()
        
        layout.addLayout(actions_layout)
        
        # Team Overview Section
        team_section = section_header("Team Overview", level=2)
        layout.addWidget(team_section)
        
        # Team metrics
        team_layout = QHBoxLayout()
        team_layout.setSpacing(16)
        
        try:
            members = self.repo.members()
            team_size = len(members)
            
            # Calculate team metrics
            active_members = len([m for m in members if self.repo.current_load(m['id']) > 0])
            avg_load = sum(self.repo.current_load(m['id']) for m in members) / max(team_size, 1)
            
            self.team_size_card = metric_card("Team Size", str(team_size), "Total members")
            self.active_card = metric_card("Active Members", str(active_members), "Currently working")
            self.avg_load_card = metric_card("Avg Load", f"{avg_load:.1f}", "Tasks per member")
            
            team_layout.addWidget(self.team_size_card)
            team_layout.addWidget(self.active_card)
            team_layout.addWidget(self.avg_load_card)
            
        except Exception:
            # Fallback if members() method doesn't exist
            self.team_size_card = metric_card("Team Size", "N/A", "Not available")
            team_layout.addWidget(self.team_size_card)
        
        layout.addLayout(team_layout)
        
        # Quick Actions
        quick_actions_header = section_header("Quick Actions", level=2)
        layout.addWidget(quick_actions_header)
        
        quick_actions_layout = QHBoxLayout()
        quick_actions_layout.setSpacing(12)
        
        add_task_btn = modern_button("Add Task", "success", "medium")
        add_okr_btn = modern_button("Add OKR", "info", "medium")
        schedule_1on1_btn = modern_button("Schedule 1:1", "warning", "medium")
        
        quick_actions_layout.addWidget(add_task_btn)
        quick_actions_layout.addWidget(add_okr_btn)
        quick_actions_layout.addWidget(schedule_1on1_btn)
        quick_actions_layout.addStretch()
        
        layout.addLayout(quick_actions_layout)
        
        # Status Bar
        status_frame = QFrame()
        status_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['surface']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                padding: 8px;
                margin-top: 16px;
            }}
        """)
        status_layout = QHBoxLayout(status_frame)
        
        self.status_label = QLabel("Dashboard loaded successfully")
        self.status_label.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            font-size: 12px;
        """)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        
        layout.addWidget(status_frame)
        layout.addStretch()
    
    def refresh_data(self):
        """Refresh all dashboard data."""
        try:
            # Update metrics
            total_tasks = self.repo.count_tasks()
            q1_tasks = self.repo.count_tasks(quadrant=1)
            q2_tasks = self.repo.count_tasks(quadrant=2)
            burnout_risk = self.repo.burnout_risk()
            
            # Update metric cards
            self.tasks_card.findChild(QLabel).setText(str(total_tasks))
            self.q1_card.findChild(QLabel).setText(str(q1_tasks))
            self.q2_card.findChild(QLabel).setText(str(q2_tasks))
            self.burnout_card.findChild(QLabel).setText(f"{burnout_risk}%")
            
            # Update status
            self.status_label.setText(f"Last updated: {self.get_current_time()}")
            
        except Exception as e:
            self.status_label.setText(f"Error refreshing data: {str(e)}")
    
    def auto_classify_tasks(self):
        """Auto-classify all tasks using Eisenhower matrix."""
        try:
            self.repo.auto_classify_all()
            self.refresh_data()
            self.status_label.setText("Tasks auto-classified successfully")
        except Exception as e:
            self.status_label.setText(f"Error auto-classifying tasks: {str(e)}")
    
    def open_task_board(self):
        """Signal to open the task board tab."""
        # This would need to be implemented with a signal system
        self.status_label.setText("Task board navigation not implemented")
    
    def get_current_time(self):
        """Get current time as string."""
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")
