
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QLabel

class DelegationAssistant(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Delegation Assistant"))
        self.title = QLineEdit(); self.title.setPlaceholderText("Type task title or brief..."); lay.addWidget(self.title)
        btn = QPushButton("Suggest Owners"); btn.clicked.connect(self.suggest); lay.addWidget(btn)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(["Member","Score","Current Load","Overall GVA"]); lay.addWidget(self.table)

    def suggest(self):
        s = self.repo.suggest_delegation(self.title.text())
        self.table.setRowCount(0)
        for rec in s:
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(rec['member']['name']))
            self.table.setItem(r,1,QTableWidgetItem(str(rec['score'])))
            self.table.setItem(r,2,QTableWidgetItem(str(rec['load'])))
            self.table.setItem(r,3,QTableWidgetItem(f"{rec['gva']:.2f}"))
