
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QSpinBox, QPushButton, QLabel, QTableWidget, QTableWidgetItem
from PySide6.QtCore import QDate

ITEMS = [
    ("clarity","Work clarity"),
    ("progress","Visible progress"),
    ("safety","Psychological safety"),
    ("workload","Workload fairness"),
    ("growth","Growth & learning"),
    ("recognition","Recognition"),
    ("alignment","Goal alignment")
]

class HealthMonitor(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Team Health — weekly pulse (1..5)"))
        self.inputs = {}; form = QFormLayout()
        for code, label in ITEMS:
            s = QSpinBox(); s.setRange(1,5); s.setValue(4); self.inputs[code]=s; form.addRow(label, s)
        lay.addLayout(form)
        btn = QPushButton("Save this week's pulse"); btn.clicked.connect(self.save); lay.addWidget(btn)
        self.table = QTableWidget(0, len(ITEMS)+1); self.table.setHorizontalHeaderLabels(["Week"]+[lbl for _,lbl in ITEMS]); lay.addWidget(self.table)
        self.refresh()

    def save(self):
        week = QDate.currentDate().toString("yyyy-ww")
        payload = { code: self.inputs[code].value() for code,_ in ITEMS }
        self.repo.record_health(week, payload)
        self.refresh()

    def refresh(self):
        rows = self.repo.health_history(8); self.table.setRowCount(0)
        for rec in rows:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(rec['week']))
            for c,(code,_) in enumerate(ITEMS, start=1):
                self.table.setItem(r,c,QTableWidgetItem(str(int(rec.get(code,0)))))
