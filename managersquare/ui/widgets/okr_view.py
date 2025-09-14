
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QMessageBox, QComboBox
from PySide6.QtCore import Qt

class OKRView(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        lay = QVBoxLayout(self)
        t = QLabel("OKRs — Objectives & Key Results"); t.setStyleSheet("font-size:18px;font-weight:600;"); lay.addWidget(t)

        row = QHBoxLayout()
        self.obj_title = QLineEdit(); self.obj_title.setPlaceholderText("New Objective title…")
        self.obj_owner = QComboBox()
        for (id_, name) in self.repo.list_member_pairs():
            self.obj_owner.addItem(name, id_)
        btn_add = QPushButton("Add Objective"); btn_add.clicked.connect(self.add_objective)
        row.addWidget(self.obj_title); row.addWidget(self.obj_owner); row.addWidget(btn_add)
        lay.addLayout(row)

        self.table = QTableWidget(0, 5); self.table.setHorizontalHeaderLabels(["Objective","Owner","# KRs","Progress %","Link Tasks → Obj"])
        lay.addWidget(self.table)
        self.refresh()

    def refresh(self):
        objs = self.repo.all_objectives()
        self.table.setRowCount(0)
        for o in objs:
            krs = self.repo.key_results_for(o['id'])
            progress = int(sum(kr['current']/max(1,kr['target']) for kr in krs)/max(1,len(krs))*100) if krs else 0
            r = self.table.rowCount(); self.table.insertRow(r)
            self.table.setItem(r,0,QTableWidgetItem(o['title']))
            self.table.setItem(r,1,QTableWidgetItem(self.repo.member_name(o['owner_id']) or "-"))
            self.table.setItem(r,2,QTableWidgetItem(str(len(krs))))
            self.table.setItem(r,3,QTableWidgetItem(str(progress)))
            # simple link: set all unlinked Q2 tasks to this objective
            btn = QPushButton("Link Q2 tasks here")
            btn.clicked.connect(lambda _, oid=o['id']: self.link_tasks(oid))
            self.table.setCellWidget(r,4, btn)

    def add_objective(self):
        title = self.obj_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Empty", "Enter objective title."); return
        owner_id = self.obj_owner.currentData()
        self.repo.add_objective(title=title, owner_id=owner_id)
        self.obj_title.clear(); self.refresh()

    def link_tasks(self, objective_id:int):
        self.repo.link_q2_tasks_to_objective(objective_id)
        QMessageBox.information(self, "Linked", "Q2 (Important, Not Urgent) tasks linked to the objective.")
        self.refresh()
