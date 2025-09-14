
from PySide6.QtWidgets import QMainWindow, QTabWidget
from .widgets.dashboard import Dashboard
from .widgets.task_board import TaskBoard
from .widgets.okr_view import OKRView
from .widgets.one_on_one import OneOnOne
from .widgets.nudge_center import NudgeCenter
from .widgets.coach_panel import CoachPanel
from .widgets.meeting_optimizer import MeetingOptimizer
from .widgets.delegation import DelegationAssistant
from .widgets.health_monitor import HealthMonitor
from .widgets.gva_map import GVAMap
from .widgets.manager_readme import ManagerReadme
from .widgets.import_export import ImportExport

class MainWindow(QMainWindow):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        self.setWindowTitle("Managersquare — Manager²")
        self.resize(1200, 780)
        tabs = QTabWidget()
        tabs.addTab(Dashboard(repo), "Dashboard")
        tabs.addTab(TaskBoard(repo), "Tasks")
        tabs.addTab(OKRView(repo), "OKRs")
        tabs.addTab(OneOnOne(repo), "1:1")
        tabs.addTab(NudgeCenter(repo), "Nudges")
        tabs.addTab(CoachPanel(repo), "Coach")
        tabs.addTab(MeetingOptimizer(repo), "Meetings")
        tabs.addTab(DelegationAssistant(repo), "Delegate")
        tabs.addTab(HealthMonitor(repo), "Health")
        tabs.addTab(GVAMap(repo), "GVA Map")
        tabs.addTab(ManagerReadme(repo), "Mgr README")
        tabs.addTab(ImportExport(repo), "Import/Export")
        self.setCentralWidget(tabs)
