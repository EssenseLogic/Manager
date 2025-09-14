
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, QLineEdit, QPushButton, QLabel, QComboBox, QMessageBox
from PySide6.QtCore import Qt
from ..widgets.utils import card
from ...core.insights import eisenhower_quadrant

class TaskBoard(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        h = QLabel("Eisenhower Task Board"); h.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(h)

        row = QHBoxLayout()
        self.title = QLineEdit(); self.title.setPlaceholderText("Quick add task title…")
        self.owner = QComboBox()
        for (id_, name) in self.repo.list_member_pairs():
            self.owner.addItem(name, id_)
        self.urg = QComboBox(); self.urg.addItems(["Not Urgent","Urgent"])
        self.imp = QComboBox(); self.imp.addItems(["Not Important","Important"])
        btn = QPushButton("Add"); btn.clicked.connect(self.add_task)
        for w in (self.title,self.owner,self.urg,self.imp,btn): row.addWidget(w)
        lay.addLayout(row)

        cols = QHBoxLayout(); lay.addLayout(cols)
        self.lists = {}
        for q,title in [(1,"Q1 Do"),(2,"Q2 Schedule"),(3,"Q3 Delegate"),(4,"Q4 Delete")]:
            lw = QListWidget(); lw.setObjectName(f"Q{q}"); self.lists[q]=lw
            cols.addWidget(card(title, lw))
        self.refresh()

    def refresh(self):
        for lw in self.lists.values(): lw.clear()
        for t in self.repo.all_tasks():
            it = QListWidgetItem(f"{t['title']}  • Owner:{self.repo.member_name(t['owner_id']) or '-'}  • Due:{t['due_date'] or '-'}  • Obj:{t.get('objective_id') or '-'}")
            it.setData(Qt.UserRole, t['id'])
            self.lists[t['quadrant']].addItem(it)

    def add_task(self):
        title = self.title.text().strip()
        if not title:
            QMessageBox.warning(self, "Empty", "Enter task title."); return
        owner_id = self.owner.currentData()
        urg = 1 if self.urg.currentIndex()==1 else 0
        imp = 1 if self.imp.currentIndex()==1 else 0
        q = eisenhower_quadrant(urg, imp)
        self.repo.add_task(title=title, owner_id=owner_id, urgency=urg, importance=imp, quadrant=q)
        self.title.clear(); self.refresh()
